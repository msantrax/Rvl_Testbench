import logging

from BSP import Signal

logger = logging.getLogger(__name__)

from datetime import datetime
import sys

import psycopg2

from sqlalchemy import (MetaData, create_engine)
from sqlalchemy.types import *
from sqlalchemy import (Table, Column, ForeignKey, Identity)
from sqlalchemy import insert, text



class DBServer:

    # df_schema = {
    #     "id"        : Integer,
    #     'md5'       : Text,
    #     'odir'      : Text,
    #     'ofile'     : Text,
    #     'mfile'     : Text,
    #     'type'      : Text,
    #     'keywords'  : Integer,
    #     'volume'    : Text,
    #     'isbn'      : Text,
    #     'edition'   : Text,
    #     'year'      : Text,
    #     'editor'    : Text,
    #     'segment'   : Text,
    #     'status'    : Text,
    #     'size'      : Integer,
    #     'flag1'     : Boolean,
    #     'flag2'     : BOOLEAN,
    #     'value1'    : Integer,
    #     'action'    : Text
    # }

    # bookstable: str = '''CREATE TABLE IF NOT EXISTS "public"."bookstest"(
    #            index SERIAL PRIMARY KEY,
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
    #         CREATE INDEX IF NOT EXISTS bookstest_index ON "public"."bookstest"(index);
    #         '''




    def __init__(self, qlog=None):

        self.configLogger(qlog)

        self.conn = None
        self.init_connection()
        self.metadata = MetaData()
        self.tables = dict()
        logger.info("Books connection done")



    def init_connection(self, dbname='books1', hostaddr='192.168.15.138', hostport='5432'):

        try:
            self.conn = psycopg2.connect(dbname='books', hostaddr='127.0.0.1',  user='opus',  password='opus')
            self.cur = self.conn.cursor()

            self.engine = create_engine('postgresql://opus:opus@127.0.0.1:5432/books')

            #self.cur.execute("SELECT COUNT(*) FROM bascon8a")

            self.cur.execute(" SELECT tablename FROM pg_tables WHERE schemaname NOT IN('pg_catalog', \
            'information_schema') and tablename like '%bascon%'")

            btbls = []
            while True:
                row = self.cur.fetchone()
                if row == None: break
                btbls.append(row[0])

            logger.info("Available Tables : {}".format(btbls))

        except (Exception, psycopg2.DatabaseError) as error:
            logger.info("Failed to connect to Postgres server, dbservices not available")
        finally:
            if self.conn is not None:
                self.conn.close()



    def close_connection(self):

        if self.conn is not None:
            self.conn.close()


    def configLogger(self, qlog):

        logger.setLevel(logging.DEBUG)
        if qlog is None:
            ch = logging.StreamHandler()
        else:
            ch = logging.StreamHandler(qlog)

        formatter = logging.Formatter('%(msecs)07.2f - %(levelno)s - %(message)s')
        ch.setFormatter(formatter)
        logger.addHandler(ch)


    # =========================================== SERVICES ============================================================


    def register_droptable(self, name='bascon1_drop'):

        if name in self.tables:
            return self.tables[name]

        pgtable = Table(name, self.metadata,
                        Column("id", Integer, Identity(start=1), primary_key=True),
                        Column("md5", String(32), index=True),
                        Column("root_path", String()),
                        Column("filename", String()),
                        Column("size", Integer(), default=0),
                        Column("created", DateTime(), default=datetime.now()),
                        Column("updated", DateTime(), default=datetime.now(), onupdate=datetime.now()),
                        Column("extension", String(16), default='pdf'),

                        Column("keywords", String(), default=':'),

                        Column("flag1", Boolean(), default=False),
                        Column("flag2", Boolean(), default=False),
                        Column("value1B", Integer(), default=0),
                        Column("action", String()),
                        Column("temp_path1", String()),
                        Column("temp_path2", String()),
                )

        self.tables[name]=pgtable
        return pgtable


    def register_worktables(self, prefix='bascon_seed_a'):

        droptbl = prefix + '_drop'

        if prefix in self.tables:
            return self.tables[prefix], self.tables[droptbl]

        pgtable = Table(prefix, self.metadata,
                        Column("id", Integer, Identity(start=1), primary_key=True),
                        Column("md5", String(32), index=True, unique=True),
                        Column("root_path", String()),
                        Column("filename", String()),
                        Column("namehash", BigInteger),
                        Column("fsize", Integer(), default=0),
                        Column("created", DateTime(), default=datetime.now()),
                        Column("updated", DateTime(), default=datetime.now(), onupdate=datetime.now()),
                        Column("fextension", String(16), default='pdf'),

                        Column("fclass", String(), default=':'),
                        Column("repo", String(), default=':'),
                        Column("keywords", String(), default=':'),

                        Column("edition", Integer(), default=1),
                        Column("volume", Integer(), default=0),
                        Column("year", Integer(), default=2023),
                        Column("isbn", String(10)),
                        Column("authors", String()),
                        Column("editor", String()),

                        Column("hastext", Boolean(), default=True),
                        Column("textfile", String()),
                        Column("hastoc", Boolean(), default=True),

                        Column("flag1", Boolean(), default=False),
                        Column("flag2", Boolean(), default=False),
                        Column("value1b", Integer(), default=0),
                        Column("faction", String()),
                        Column("temp_path1", String()),
                        Column("temp_path2", String()),
                        )

        self.tables[prefix]=pgtable


        droptable = Table(droptbl, self.metadata,
                          Column("id", Integer, Identity(start=1), primary_key=True),
                          Column("md5", String(32)),
                          Column("root_path", String()),
                          Column("filename", String()),
                          Column("colision", String()),
                          Column("namehash", BigInteger),
                          Column("fsize", Integer(), default=0),

                          Column("created", DateTime(), default=datetime.now()),
                          Column("updated", DateTime(), default=datetime.now(), onupdate=datetime.now()),
                          Column("fextension", String(16), default='pdf'),

                          Column("fclass", String(), default=':'),
                          Column("repo", String(), default=':'),
                          Column("keywords", String(), default=':'),

                          Column("flag1", Boolean(), default=False),
                          Column("value1b", Integer(), default=0),
                          Column("temp_path1", String()),
                          Column("temp_path2", String()),
                )

        self.tables[droptbl]=droptable

        return pgtable, droptable


    def insert_bascon(self, data=None, name='bascon_seed'):

        wtbl = self.tables[name]
        wins = wtbl.insert()

        try:
            with self.engine.connect() as connection:
                result = connection.execute(wins, data)
                pk = result.inserted_primary_key[0]
                return pk, "Added record {}: {} / {}".format(pk, data['md5'][0:5],data['filename'])
        except Exception as target:
            return 0, "\n\r======= Duplicate record: {} / {}".format(data['md5'][0:5], data['filename'][0:15] )


    def insert_dropitem(self, data=None, name='bascon1'):

        dtbl = self.tables[name+'_drop']
        dins = dtbl.insert()

        try:
            with self.engine.connect() as connection:
                result = connection.execute(dins, data)
                pk = result.inserted_primary_key[0]
                return pk, "Inserted Duplicate {}: {} / {}".format(pk, data['md5'][0:5],data['filename'][0:15])
        except Exception as target:
            return 0, "===Failed to insert drop item: {} / {} -> {}".format(data['md5'][0:5], data['filename'][0:15], target)


    def create_alchtable(self, name='bascon1'):

        if not name in self.tables:
            wtbl, droptbl = self.register_worktables(name)
        else:
            wtbl = self.tables[name]
            droptbl= self.tables[name+'_drop']

        try:
            wtbl.drop(self.engine)
            droptbl.drop(self.engine)
        except (Exception ):
            extype, value, traceback = sys.exc_info()
            logger.info("Exception : {}".format(value))

        wtbl.create(self.engine)
        droptbl.create(self.engine)

        logger.info("{} tables created".format(name))





    # STATES ===========================================================================================================


    # DBSERVER:TESTSANITY
    def sm_TestSanity(self, payload=None):

        logger.info("Doing Test Sys Sanity...")
        self.registerSignal(Signal(self, verb='TCPCALLBACK', payload='TestSanity'))


    # SCAN:SCANINIT
    def sm_ScanInit(self, payload=None):

        logger.info("Scanner is on init")

        # self.dbs = DBServer()

        self.bascon100, self.bascon100_drop = self.dbs.register_worktables()
        # self.df8 = pd.read_parquet('Lists/df8.parquet')
        # self.df8.to_sql('bascondf8_100324A', self.dbs.engine, if_exists='replace')
        logger.info("Scanner Init Done")


    def createBooksTable (self, name ='temp_table'):

        query = self.bookstable
        res = self.cur.execute(query)
        self.conn.commit()
        logger.info("Table created")


