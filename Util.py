
import logging, re
from datetime import datetime
import time
import locale
import jsons, json
import send2trash
import hashlib

logger = logging.getLogger(__name__)


def get_id() -> int:
    # p0 = int(time.time())
    p1 = int(time.time()*1000)
    while (int(time.time()*1000) == p1):
        pass
    return int(time.time()*1000)

def get_shortid() -> int:
    # p0 = int(time.time())
    p1 = int(time.time())
    while (int(time.time()) == p1):
        pass
    return int(time.time())



def get_md5(token=None) -> str:

    if token == None:
        token = str(get_id())

    result = hashlib.md5(token.encode())
    return result.hexdigest()


def configLogger(qlog=None):
    logger.setLevel(logging.DEBUG)

    if qlog is None:
        ch = logging.StreamHandler()
    else:
        ch = logging.StreamHandler(qlog)

    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(msecs)6.2f - %(levelno)s - %(message)s')
    ch.setFormatter(formatter)
    logger.addHandler(ch)

def SDate2JavaMillis (sdate, format='%B %d %H:%M:%S %Y', offset=3600):

    try:
        # dt1 = datetime.strptime(sdate, '%b %d %H:%M:%S %Y')
        locale.setlocale(locale.LC_ALL, 'en_US.UTF8')
        sdate = sdate.replace('\n', "").strip()

        dt1 = datetime.strptime(sdate, format)
    except Exception as e:
        logger.debug('Utils failed to converted sdate {} due {}'.format(sdate, e.__repr__()))
        return 0

    tstamp = int((dt1.timestamp()-offset)*1000)
    return tstamp

def LocatedDate2JavaMillis(sdata):

    # 'BuildPressure(23.802 780.000 751.697)mmHg [VOL Down] December 30 10:27:58 2020'
    mpat=re.compile (r'(January|February|March|April|May|June|July|August|September|October|November|December)(.{17})')
    m = re.search(mpat,sdata)
    if m is None:
        logger.debug('LocateDate unable to find any date in "{}"'.format(sdata))
        return 0
    else:
        joins = m.group()
        tstamp = SDate2JavaMillis(joins)
        return tstamp

def stripTail(sdata, slice):

    sout = sdata[len(sdata)-slice:]
    return sout

def Epoch2SDate(epoch, format='%B %d %H:%M:%S %Y'):

    dt1 = datetime.fromtimestamp(epoch)
    sdate = datetime.strftime(dt1, format)
    return sdate


def load_class_from_string(class_string):
    """
    Load and return a class from a string representation. The string should represent
    the full dotted path of the class (e.g., 'module.submodule.ClassName').

    This function dynamically imports the module and retrieves the class object
    specified in the string. It is typically used for situations where class names
    and their locations are not hardcoded but instead determined at runtime.

    :param class_string: A string representing the full dotted path to the class
                         to be loaded. Must include at least one dot (".").
    :type class_string: str
    :return: The class object represented by the provided class string.
    :rtype: type
    :raises TypeError: If `class_string` is not of type `str`.
    :raises ValueError: If `class_string` does not contain at least one dot.
    :raises ImportError: If the module specified by `class_string` cannot be
                         imported.
    :raises AttributeError: If the class specified by `class_string` cannot
                            be found in the module.
    """
    if not isinstance(class_string, str):
        raise TypeError("class_string must be a string")
    if '.' not in class_string:
        raise ValueError("class_string must contain at least one dot character")
    parts = class_string.split('.')
    module_name = ".".join(parts[:-1])
    try:
        current_module = __import__(module_name)
        try:
            for comp in parts[1:]:
                current_module = getattr(current_module, comp)
            return current_module
        except AttributeError as e:
            logger.debug(f'Attribute error when loading class {class_string}: {str(e)}')
            raise
    except ImportError as e:
        logger.debug(f'Import error when loading module {module_name}: {str(e)}')
        raise


def pprintJson (obj):

    jobj = json.loads(jsons.dumps(obj))
    dumped = json.dumps(jobj, indent=4)
    return dumped

def saveJson (obj, path):

    try:

        dumped = pprintJson(obj)
        with open(path, 'wt') as fhandle:
            fhandle.write(dumped)
            fhandle.close()
    except Exception as e:
        logger.debug('Failed to save JSON {} due {}'.format(path, e.__repr__()))

def loadJson (path, obj):

    try:
        with open(path, 'rt') as fhandle:
            data = fhandle.read()
            instance = jsons.loads(data, obj)
            fhandle.close()
            return instance
    except Exception as e :
        logger.debug('Failed to load JSON {} due {}'.format(path, e.__repr__()))
        return None

def int_to_bytes(x: int) -> bytes:
    byt = x.to_bytes((x.bit_length() + 7) // 8, 'big')
    return byt


def trash (path):

    try:
        send2trash.send2trash(path)
        return True
    except:
        return False

class StringBuilder(object):

    def __init__(self, val):
        self.store = [val]
        self.indent = '  '

    def __iadd__(self, value):
        self.store.append(value)
        return self

    def appendln(self, value):
        self.store.append(value + '\n\r')
        return self

    def appendind(self, value, indent):
        for _ in range(indent):
            self.store.append(self.indent)
        self.store.append(value)
        return self

    def __str__(self):
        return "".join(self.store)





