import datetime
import logging
import shutil, os
import re
import time
from dataclasses import dataclass
from pathlib import Path

import send2trash
import jsons, json

import Util
import Util as util

import subprocess
import shlex

import pandas as pd
import numpy as np

import sqlite3
import psycopg2
from sqlalchemy import create_engine, select

import RunSM
from BSP import Signal
from DBServer import DBServer

logger = logging.getLogger(__name__)


@dataclass
class Car:
    color: str
    owner: str


class Scanner():

    ftypes = ('\.pdf', '\.pdf_1', '\.djvu', '\.epub', '\.chm', '\.ps', '\.mobi', '\.txt',
              '\.azw3', '\.zip', '\.rar', '\.xls', '\.mp3', '\.mp4', '\.avi', '\.doc', '\.iso')
    stypes = "|".join(str(item) for item in ftypes)
    fregex = re.compile(stypes)

    columns = ['md5', 'odir', 'ofile', 'mfile', 'type', 'status', 'size', 'flag1', 'flag2', 'value1']


    def __init__(self, qlog=None):

        self.runsm: RunSM
        self.configLogger(qlog)
        logger.info("Scanner is booting")
        self.sm_ScanInit()
        self.scanDir('/Bascon/Books/Tests/Tera2')



    def setRunSM(self, rsm):
        self.runsm = rsm

    def configLogger(self, qlog):

        logger.setLevel(logging.DEBUG)
        if qlog is None:
            ch = logging.StreamHandler()
        else:
            ch = logging.StreamHandler(qlog)

        formatter = logging.Formatter('%(msecs)07.2f - %(levelno)s - %(message)s')
        ch.setFormatter(formatter)
        logger.addHandler(ch)


    def execute(self, cmd):

        popen = subprocess.Popen(cmd, stdout=subprocess.PIPE, universal_newlines=True)

        for stdout_line in iter(popen.stdout.readline, ""):
            yield stdout_line

        popen.stdout.close()
        return_code = popen.wait()

        if return_code:
            raise subprocess.CalledProcessError(return_code, cmd)

    def concatExecute(self, cmd, aslist=True):
        """
        The concatExecute function is a wrapper for the execute function. It takes in a list of commands and returns
        a single string with all of the output from each command concatenated together.

        :param self: Reference the class object itself
        :param cmd: Pass the command to be executed
        :param aslist=True: Return the output of the function as a list
        :return: A list of strings
        :doc-author: Trelent
        """

        out = list()
        cmd = shlex.split(cmd)

        try:
            for line in self.execute(cmd):
                out.append(line)
        except subprocess.CalledProcessError:
            logger.info("Called processor error")

        return out


    def getColumns(self):

        coldict = {}
        for ckey in self.columns:
            coldict[ckey] = []
        return coldict

    def locateSufix(self, fname):

        fname = fname.lower()
        fname = fname[len(fname)-6:]
        mo = re.search(self.fregex, fname)
        return mo

    def scanLegfile(self, name='') -> pd.DataFrame:

        out1 = self.concatExecute('cat {}'.format(name))
        coldict = self.getColumns()

        count = 0
        for item in out1:
            pos = item.find('Inserted')
            if pos != -1:
                path = item[69:].replace('\n', '').strip()
                file = os.path.basename(path)
                mo = self.locateSufix(file)

                coldict['md5'].append(item[34:66])
                coldict['odir'].append(os.path.dirname(path))
                coldict['ofile'].append(os.path.basename(path))

                otyp = 'None' if mo == None else mo.string[mo.regs[0][0] + 1: mo.regs[0][1]]
                coldict['type'].append(otyp)

                coldict['status'].append('findex')
                coldict['size'].append(0)

                coldict['flag1'].append(False)
                coldict['flag2'].append(False)
                coldict['value1'].append(0)

        df1 = pd.DataFrame(coldict)
        logger.info("{} Dataframe loaded {} records".format(name, df1.size / 4))

        return df1


    def scanDir(self, name='', output='Bascon100', refdf=None):

        wtbl = self.dbs.tables['bascon_seed_a']
        dtbl = self.dbs.tables['bascon_seed_a_drop']


        # wtbl.create(self.dbs.engine)
        # dtbl.create(self.dbs.engine)

        wins = wtbl.insert()
        dins = dtbl.insert()

        # for col in iter(self.bascon100.columns):
        #     logger.info("Col = {}".format (col.name))

        dest_idx = 100
        max_files = 500
        filecount = 0


        outdir = 'Bascon{}'.format(dest_idx)
        fdest = name + '/Out/' + outdir


        for foldername, subfolders, filenames in os.walk(name):

            logger.info("")
            logger.info("Current Folder is {}".format(foldername))
            if 'Out' in foldername: continue

            folderleaf = foldername.replace(name, "")
            fl = re.sub(r'/Bascon\d', '', folderleaf)
            folderkeys = fl.replace('/', ":")


            for filename in filenames:

                logger.info("Found file '{}'".format(filename))

                data ={}
                path = foldername + '/' + filename
                fhash = hash(filename)

                # mo = self.locateSufix(file)
                # otyp = 'None' if mo == None else mo.string[mo.regs[0][0] + 1: mo.regs[0][1]]
                # coldict['type'].append(otyp)

                fsize = os.path.getsize('{}/{}'.format(foldername, filename))
                m_time = os.path.getmtime('{}/{}'.format(foldername, filename))
                dt_m = datetime.datetime.fromtimestamp(m_time)

                data["temp_path1"] = path
                data["root_path"] = outdir
                data["filename"] = filename
                data["namehash"] = fhash
                data["fextension"] = 'pdf'
                data["fsize"] = fsize
                data["created"] = dt_m
                data["keywords"] = folderkeys

                md5out = self.concatExecute('md5sum {}/{}'.format(foldername, filename))
                if md5out == None or len(md5out) == 0:
                    logger.info("\nCould not calculate md5 of {} ".format(filename))
                    return
                else:
                    md5out = md5out[0]
                    if len(md5out) > 32:
                        calcmd5 = md5out[:32]
                        data["md5"] = calcmd5
                        # logger.info("{} : CALCULATED with {}".format(filename[0:10], calcmd5))

                try:
                    with self.dbs.engine.connect() as connection:

                        hasmd5 = select(wtbl.c.md5, wtbl.c.filename).where(wtbl.c.md5 == calcmd5)
                        row = connection.execute(hasmd5).first()
                        if row != None :
                            fn = row.filename
                            # Duplicated Record
                            logger.info("======= Duplicate record: {} / {}".format(data['md5'], data['filename']))
                            data["root_path"] = 'Drop'
                            data["colision"] = fn

                            result = connection.execute(dins, data)
                            pk = result.inserted_primary_key[0]
                            logger.info("Added DROPPED {}: {} / {}".format(pk, data["md5"], data['filename']))
                            drop_path = name + '/Out/Drop/' + filename
                            shutil.move(path, drop_path)
                            logger.info("DROPPED file from '{}' to '{}'".format(path, drop_path))

                        else :
                            filecount = filecount + 1
                            if (filecount > max_files):
                                dest_idx = dest_idx + 1
                                filecount = 0
                                outdir = 'Bascon{}'.format(dest_idx)
                                fdest = name + '/Out/' + outdir
                                Path(fdest).mkdir()
                                data["root_path"] = outdir

                            result = connection.execute(wins, data)
                            pk = result.inserted_primary_key[0]
                            logger.info("Added record {}: {} / {}".format(pk, data["md5"], data['filename']))
                            movepath = fdest + '/' + filename
                            shutil.move(path, movepath)
                            logger.info("Moved file from '{}' to '{}'".format(path, movepath))

                except Exception as target:
                    logger.info("\n\r======= SQL Failed with: {}".format(target))
                    return

        # df100 = pd.DataFrame(coldict)
        # logger.info("{} Dataframe loaded {} records".format(name, df100.size / 4))
        # df100.to_parquet('df8.parquet', compression=None)

        logger.info("Done scanning directory {}".format(name))

        return None


    def scanDirFile(self, name="", refdf=None):

        out1 = self.concatExecute('cat {}'.format(name))
        coldict = self.getColumns()

        count = 0
        for item in out1:
            path = item.replace('\n', '').strip()
            dir = os.path.dirname(path)
            if dir =='' or dir =="." : continue
            file = os.path.basename(path)
            coldict['odir'].append(dir)
            coldict['ofile'].append(file)
            mo = self.locateSufix(file)
            otyp = 'None' if mo == None else mo.string[mo.regs[0][0] + 1: mo.regs[0][1]]
            coldict['type'].append(otyp)

            try:
                # found = refdf[refdf['ofile'].str.match(file, na=False)]
                found = refdf[refdf['ofile'] == file]
            except :
                print ("\nHARD TO MATCH !!!  : {}".format (file))
                coldict['md5'].append("")
                coldict['status'].append('bad_name')
                coldict['size'].append(0)
                coldict['flag1'].append(False)
                coldict['flag2'].append(False)
                coldict['value1'].append(0)
                continue

            dfok = len(found)

            if dfok == 1:
                # logger.info("{} : found with {}".format(file, found.iloc[0]['md5']))
                print (dfok, end="")
                coldict['md5'].append(found.iloc[0]['md5'])
                coldict['status'].append('checked')
                fsize = os.path.getsize('/Bascon/WB/Bascon/WB/{}'.format(path))
                coldict['size'].append(fsize)
            else:

                md5out = self.concatExecute('md5sum /Bascon/WB/Bascon/WB/{}'.format(path))
                if md5out == None or len(md5out) == 0:
                    logger.info("\nCould not calculate md5 of {} ".format(file))
                    coldict['md5'].append("")
                    coldict['status'].append('md5 error')
                    coldict['size'].append(0)
                else:
                    md5out = md5out[0]
                    if len(md5out) > 32 :
                        calcmd5 = md5out[:32]
                        coldict['md5'].append(calcmd5)
                        logger.info("\n{} : CALCULATED with {}".format(file, calcmd5))
                        if dfok > 0 :
                            coldict['status'].append('duplicate md5')
                        else:
                            coldict['status'].append('calculated')
                        fsize = os.path.getsize('/Bascon/WB/Bascon/WB/{}'.format(path))
                        coldict['size'].append(fsize)

            coldict['flag1'].append(False)
            coldict['flag2'].append(False)
            coldict['value1'].append(0)

            lastvmd5 = coldict['md5'][-1]
            for vmd5idx in range(len(coldict['md5'])-1):
                localvmd5 = coldict['md5'][vmd5idx]
                if lastvmd5 == localvmd5 :
                    print ("Duplicate : {} craches to {}".format(file, "BURP")) #  coldict['ofile'][vmd5idx]))
                    coldict['status'][-1] = 'duplicate name'

            colkeys = coldict.keys()
            keysum = 0
            for key in  colkeys:
                keysum += len(coldict[key])

            keyitems = keysum / len(colkeys)
            modkeyitems = keysum % len(colkeys)
            if modkeyitems != 0 :
                logger.info("\n coldict Failed ")

            logger.info("\n key sum = {} - keyitems = {}:".format(keysum, keyitems))

        print("")

        df10 = pd.DataFrame(coldict)
        df10.to_parquet('df5.parquet', compression=None)

        return True


    # STATES ===========================================================================================================


    # SCAN:SCANINIT
    def sm_ScanInit(self, payload=None):

        logger.info("Scanner is on init")

        self.dbs = DBServer()
        self.bascon100, self.bascon100_drop = self.dbs.register_worktables()
        #self.df8 = pd.read_parquet('Lists/df8.parquet')
        # self.df8.to_sql('bascondf8_100324A', self.dbs.engine, if_exists='replace')
        logger.info("Scanner Init Done")



    # SCAN:SCANTEST
    def sm_ScanTest(self, payload):
        logger.info("Scanner is testing...")

        for path in self.execute(["cat", "/Bascon/Recover/Directories/tera5.txt"]):
            # print(path, end="")
            pass

        sig = Signal(self, verb='TCPCALLBACK', payload=path)
        self.runsm.registerSignal(sig)

        logger.info("Scanner finished test")

    # ================================================================================================================

    # def initTables(self):
    #
    #     bascon = self.scanLegfile('./Bascon.out')
    #     bascon1 = self.scanLegfile('./Bascon1.out')
    #
    #     conn = sqlite3.connect('/Bascon/Threads/Books/Data/SQBooks')
    #     cursor = conn.cursor()
    #
    #     bascon.to_sql('BasconA', con=conn, if_exists='replace')
    #     bascon1.to_sql('Bascon1A', con=conn, if_exists='replace')
    #     logger.info("Databases were reloaded")
    #
    #     bascon.to_parquet('Bascon.parquet', compression=None)
    #     bascon1.to_parquet('Bascon1.parquet', compression=None)
    #     logger.info("Parquet files were written")
    #
    #     conn.commit()
    #     conn.close()
    #
    #
    # def makeSandbox(self, sbname='SB1', start=0):
    #
    #     self.bascon1 = pd.read_parquet('df5a.parquet')
    #     coldict = self.getColumns()
    #     colkeys = coldict.keys()
    #     sb_size = 0
    #
    #     for row in self.bascon1.itertuples():
    #         if row.index < start : continue
    #         if sb_size + row.size > 2000000000:
    #             break
    #         else:
    #             sb_size += row.size
    #         for idx, key in enumerate(colkeys):
    #             coldict[key].append(row[idx + 1])
    #             pass
    #
    #         shutil.copy('/Bascon/WB/Bascon/WB/Bascon1/{}'.format(row.ofile),
    #                     '/Bascon/WB/Bascon/WB/SB1/{}'.format(row.ofile))
    #
    #         print("file = {} - dir = {} -- {}".format(row.size, sb_size, row.ofile))
    #
    #         df_sb1 = pd.DataFrame(coldict)
    #         df_sb1.to_parquet('df_sb1.parquet', compression=None)
    #
    #




    # kws = ('Ebook', 'AUERBACH', 'Newnes', 'ISBN' )
    #
    # df_sb1 = pd.read_parquet('df_sb1.parquet')
    # coldict = self.getColumns()
    # colkeys = coldict.keys()
    # sb_size = 0
    #
    # for row in df_sb1.itertuples():
    #     print("file@{} = {} ".format(row.Index, row.ofile))
    #     fname = row.ofile

    # conn = psycopg2.connect(dbname='books1', host='127.0.0.1',  user='opus',  password='opus')
    # df5b = pd.read_parquet('df5b.parquet')
    # cursor = conn.cursor()


    # engine = create_engine('postgresql://opus:opus@localhost:5432/books1')
    # df5b.to_sql('bascon1df5', engine, if_exists='replace')

    # self.bascon1 = None
    # self.bascon1 = pd.read_parquet('Bascon1.parquet')
    # dir1 = self.scanDirFile('./wb.lst', self.bascon1)

    # sig = Signal(self, verb='TCPCALLBACK', payload="Callback @ {}".format('scaninit'))
    # self.runsm.registerSignal(sig)

    #
    # for row in bascon.itertuples():
    #     md5 = row.md5
    #     file = row.ofile


    # name = './bascon.md5'
    # out1 = self.concatExecute('cat {}'.format(name))
    # coldict = self.getColumns()

    # count = 0
    # for item in out1:

    # for row in cursor.execute("SELECT * from books1"):
    #     print("ID = ", row[0])
    #     print("NAME = ", row[1])
    #     print("MARKS = ", row[2], "\n")

    # import drda

    # conn = drda.connect(host='localhost', database='Books1', port=1527)
    # cur = conn.cursor()
    # cur.execute('select * from Books1')
    # for r in cur.fetchall():
    #     print(r[0], r[1])
    # conn.close()

    # df1 = pd.DataFrame({'md5': coldict['md5'], 'odir': coldict['odir'], 'ofile': coldict['ofile'], 'type': coldict['type']})
    # logger.info("Loaded initially {} records".format(df1.size / 4))
    # df1.to_sql ("df1.csv", index=False)

    # print ("{} -- {} : [{} - {}] - {}".format(count, md5, dir, file, mo))
    # count +=1

    # if mo == None:
    #     mo = "None"
    # else:
    #     mo = mo.string[mo.regs[0][0]: mo.regs[0][1]]
    # data[3].append(mo)

    # self.ctrl = util.loadJson(self.builder_path + entity + '.json', EntityCtrl)
    # car = Car('red', 'Guido')
    # json_obj = jsons.dump(car)
    # json_form = json.dumps(json_obj, indent=2)
    #
    # util.saveJson(car, 'Car.json')

    # out1 = self.concatExecute('find /Bascon -maxdepth 1 -type d')

    # process = subprocess.Popen('ls', stdout=subprocess.PIPE)
    #     for line in process.stdout:
    #         print(line.decode().strip())


# bookstable = '''CREATE TABLE IF NOT EXISTS "public"."{}"(
#            index bigint SERIAL PRIMARY KEY,
#            md5 text,
#            odir text,
#            ofile text,
#            mfile text,
#            type text,
#            keywords bigint,
#            volume bigint,
#            isbn text,
#            edition text,
#            year text,
#            editor text,
#            segment text,
#            status text,
#            size bigint,
#            flag1 bool,
#            flag2 bool,
#            value1 bigint
#         );
#         CREATE INDEX ix_bascon1df5_index ON "public"."{}"(index);
#
#         '''


      # self.flists = (
        #     "/Bascon/Books/CLIServer/Lists/Tera2_Bascon0.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera2_Bascon1.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera2_Bascon2.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera2_Bascon3.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera2_Bascon4.lst",
        #
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon5.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon6.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon7.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon8.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon9.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon10.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon11.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon12.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon13.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon14.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera3_Bascon15.lst",
        #
        #     "/Bascon/Books/CLIServer/Lists/Tera4_Bascon22.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera4_Bascon23.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera4_Drop.lst",
        #     "/Bascon/Books/CLIServer/Lists/Tera4_LivrosHold.lst",
        # )

        # self.path_prefix = (
        #                '/mnt/Tera2/Bascon0/',
        #                '/mnt/Tera2/Bascon1/',
        #                '/mnt/Tera2/Bascon2/',
        #                '/mnt/Tera2/Bascon3/',
        #                '/mnt/Tera2/Bascon4/',
        #
        #                '/mnt/Tera3/Bascon5/',
        #                '/mnt/Tera3/Bascon6/',
        #                '/mnt/Tera3/Bascon7/',
        #                '/mnt/Tera3/Bascon8/',
        #                '/mnt/Tera3/Bascon9/',
        #                '/mnt/Tera3/Bascon10/',
        #                '/mnt/Tera3/Bascon11/',
        #                '/mnt/Tera3/Bascon12/',
        #                '/mnt/Tera3/Bascon13/',
        #                '/mnt/Tera3/Bascon14/',
        #                '/mnt/Tera3/Bascon15/',
        #
        #                '/mnt/Tera4/Bascon22/',
        #                '/mnt/Tera4/Bascon23/',
        #                "/mnt/Tera4/Drop",
        #                "/mnt/Tera4/LivrosHold",
        # )


# coldict['status'].append('findex')
# coldict['size'].append(0)
#
# coldict['flag1'].append(False)
# coldict['flag2'].append(False)
# coldict['value1'].append(0)

# try:
#     # found = refdf[refdf['ofile'].str.match(file, na=False)]
#     found = refdf[refdf['ofile'] == file]
# except:
#     print("\nHARD TO MATCH !!!  : {}".format(file))
#     coldict['md5'].append("")
#     coldict['status'].append('bad_name')
#     coldict['size'].append(0)
#     coldict['flag1'].append(False)
#     coldict['flag2'].append(False)
#     coldict['value1'].append(0)
#     continue
#
# dfok = len(found)


# if dfok == 1:
#     # logger.info("{} : found with {}".format(file, found.iloc[0]['md5']))
#     print(dfok, end="")
#     coldict['md5'].append(found.iloc[0]['md5'])
#     coldict['status'].append('checked')
#     fsize = os.path.getsize('{}/{}'.format(path, file))
#     coldict['size'].append(fsize)
# else:
#     md5out = self.concatExecute('md5sum {}/{}'.format(foldername, file))
#     if md5out == None or len(md5out) == 0:
#         logger.info("\nCould not calculate md5 of {} ".format(file))
#         coldict['md5'].append("")
#         coldict['status'].append('md5 error')
#         coldict['size'].append(0)
#     else:
#         md5out = md5out[0]
#         if len(md5out) > 32:
#             calcmd5 = md5out[:32]
#             coldict['md5'].append(calcmd5)
#             logger.info("\n{} : CALCULATED with {}".format(file, calcmd5))
#             if dfok > 0:
#                 coldict['status'].append('duplicate md5')
#             else:
#                 coldict['status'].append('calculated')
