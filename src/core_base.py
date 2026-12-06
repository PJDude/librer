#!/usr/bin/python3

####################################################################################
#
#  Copyright (c) 2023-2026 Piotr Jochymek
#
#  MIT License
#
#  Permission is hereby granted, free of charge, to any person obtaining a copy
#  of this software and associated documentation files (the "Software"), to deal
#  in the Software without restriction, including without limitation the rights
#  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#  copies of the Software, and to permit persons to whom the Software is
#  furnished to do so, subject to the following conditions:
#
#  The above copyright notice and this permission notice shall be included in all
#  copies or substantial portions of the Software.
#
#  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#  SOFTWARE.
#
####################################################################################

from gc import disable as gc_disable, enable as gc_enable,collect as gc_collect

from json import loads as json_loads, dumps as json_dumps
from subprocess import Popen, STDOUT,DEVNULL,PIPE, run as subprocess_run

from time import sleep, perf_counter,time,strftime,localtime,mktime
from threading import Thread
from stat import FILE_ATTRIBUTE_HIDDEN as stat_FILE_ATTRIBUTE_HIDDEN
from os import cpu_count,scandir,stat,sep,name as os_name,remove as os_remove,rename,environ
from os.path import abspath,normpath,basename,dirname,join as path_join

from zipfile import ZipFile
from platform import system as platform_system,release as platform_release,node as platform_node
from re import search as re_search,compile as re_compile, sub as re_sub
import sys
from collections import defaultdict
from pathlib import Path as pathlib_Path
from signal import SIGTERM
from copy import deepcopy
from pickle import loads
from msgpack import packb, unpackb

from fnmatch import fnmatch
from zstandard import ZstdCompressor,ZstdDecompressor,train_dictionary
from pympler.asizeof import asizeof
from send2trash import send2trash as send2trash_delete
from unicodedata import normalize, combining
from psutil import disk_usage

from dateparser import parse as parse_datetime

from common import *

PARAM_INDICATOR_SIGN = '%'

DATA_FORMAT_VERSION_OLD='0019'
DATA_FORMAT_VERSION='0021'

VERSION_FILE='version.txt'
REPOS_INFO_FILE_OLD="repo.dat"
REPOS_INFO_FILE="librer_rep.dat"

SCAN_JSON_FILE = 'librer.create.json'
SEARCH_DAT_FILE = 'librer.search.json'
SIGNAL_FILE = 'signal'

CD_OK_ID = 0
CD_INDEX_ID = 1
CD_DATA_ID = 2
CD_ABORTED_ID = 3
CD_EMPTY_ID = 4

LUT_encode={}
LUT_decode={}

def prepare_LUTs():
    #global LUT_decode,LUT_encode
    for i in range(1024):
        temp_tuple = LUT_decode[i]=byte_to_bools(i)
        LUT_encode[temp_tuple]=i

prepare_LUTs()

def get_command(executable,parameters,full_file_path,shell):
    if shell:
        if PARAM_INDICATOR_SIGN in executable:
            res = executable.replace(f'"{PARAM_INDICATOR_SIGN}"',PARAM_INDICATOR_SIGN).replace(f"'{PARAM_INDICATOR_SIGN}'",PARAM_INDICATOR_SIGN).replace(PARAM_INDICATOR_SIGN,f'"{full_file_path}"')
        else:
            res = executable + ' ' + f'"{full_file_path}"'
        return res,res

    if not parameters:
        res = [executable.strip()] + [full_file_path]
    elif PARAM_INDICATOR_SIGN not in parameters:
        res = [executable.strip()] + parameters.strip().split() + [full_file_path]
    else:
        res = [executable.strip()] + [p_elem.replace(PARAM_INDICATOR_SIGN,full_file_path) for p_elem in parameters.replace(f'"{PARAM_INDICATOR_SIGN}"',PARAM_INDICATOR_SIGN).replace(f"'{PARAM_INDICATOR_SIGN}'",PARAM_INDICATOR_SIGN).strip().split() if p_elem]

    return res,' '.join(res)

#'ignore','replace','backslashreplace'
def popen_win(command,shell,stdin=DEVNULL):
    return Popen(command, stdout=PIPE, stderr=STDOUT,stdin=stdin,shell=shell,text=True,universal_newlines=True,bufsize=-1,errors='ignore',creationflags=CREATE_NO_WINDOW, encoding='utf-8')
    #,close_fds=False

def popen_lin(command,shell,stdin=DEVNULL):
    return Popen(command, stdout=PIPE, stderr=STDOUT,stdin=stdin,shell=shell,text=True,universal_newlines=True,bufsize=-1,errors='ignore',start_new_session=True, encoding='utf-8')

uni_popen = (lambda command,shell=False,stdin=DEVNULL : popen_win(command,shell,stdin)) if windows else (lambda command,shell=False,stdin=DEVNULL : popen_lin(command,shell,stdin))

def send_signal(subproc,temp_dir,kind=0):
    try:
        signal_file = sep.join([temp_dir,SIGNAL_FILE])

        temp_signal_file = signal_file+ '_temp'
        with open(temp_signal_file,'w') as tsf:
            tsf.write(str(kind))

        rename(temp_signal_file, signal_file)

    except Exception as se:
        print(f'subprocess signal error: {se}')

def kill_subprocess( subproc,print_func=lambda x,force=None : print(x) ):
    try:
        pid = subproc.pid

        if windows:
            kill_cmd = ['taskkill', '/F', '/T', '/PID', str(pid)]
            print_func( ('info',f'killing pid: {pid}'),True )
            subprocess_run(kill_cmd)
        else:
            print_func( ('info',f'killing process group of pid {pid}'),True )
            killpg(getpgid(pid), SIGTERM)

    except Exception as ke:
        print_func( ('error',f'kill_subprocess error: {ke}'),True )

def compress_with_header_update(header,data,compression,datalabel,zip_file,write_raw=False):
    try:
        filelabel=datalabel if datalabel else "HEADER"
        tablabel=datalabel if datalabel else "header"

        t0 = perf_counter()
        data_ser_mp = packb(data)
        data_ser_compr = ZstdCompressor(level=compression,threads=-1).compress(data_ser_mp) if datalabel else data_ser_mp
        t1 = perf_counter()
        tdiff=t1-t0

        size3,size2,size1=asizeof(data_ser_compr),asizeof(data_ser_mp),asizeof(data)
        header.zipinfo[tablabel]=(size3,size2,size1)
        header.compression_time[tablabel] = tdiff

        if not datalabel:
            unpacked=unpackb(data_ser_compr,strict_map_key=False)
            #print('save-unpacked:',tablabel,unpacked)

        if write_raw:
            zip_file.writestr(filelabel + ".raw",data_ser_mp)

            zip_file.writestr(filelabel + ".str",'\n'.join([str(x) for x in data]))
        else:
            zip_file.writestr(filelabel,data_ser_compr)

    except Exception as cwhue:
        raise RuntimeError(f'compression/write failed for {filelabel}: {cwhue}') from cwhue

WINDOWS_RESERVED_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}

def safe_filename(text, max_length = 64):
    try:
        text = normalize("NFKD", text)
        text = "".join(c for c in text if not combining(c))
        text = text.encode("ascii", "ignore").decode("ascii")
        text = re_sub(r'[<>:"/\\|?*\x00-\x1F]', "_", text)
        text = re_sub(r"\s+", "_", text)
        text = text.replace('__','_').replace('__','_').replace('__','_').strip("_")
        text = text.strip(" .")
        name, *rest = text.split(".")
        if name.upper() in WINDOWS_RESERVED_NAMES:
            name = f"_{name}"

        text = ".".join([name] + rest)
        if text:
            return '.' + text[:max_length]
        else :
            return ''

    except Exception as e:
        return ''

CREATION_CODE = 0
EXPORT_CODE = 1
IMPORT_CODE = 2
REPACK_CODE = 3

hist_code_2_str={CREATION_CODE:'creation ',EXPORT_CODE:'export   ',IMPORT_CODE:'import   ',REPACK_CODE:'repack   '}

record_data_fields=("fs_names","fs_codes","fs_sizes","fs_times","fs_cd_nrs","fs_parents")

#######################################################################
class Header :
    def __init__(self,label='',scan_path=''):
        self.label=label
        self.scan_path = scan_path
        self.creation_time = int(time())
        self.rid = self.creation_time #record id
        self.info = ''

        self.quant_files = 0
        self.quant_folders = 0
        self.sum_size = 0
        self.free = -1
        self.data_format_version=DATA_FORMAT_VERSION

        self.files_cde_size = 0
        self.files_cde_size_sum = 0
        self.files_cde_quant = 0
        self.files_cde_quant_sum = 0

        self.cde_size_extracted = 0

        self.items_names=0
        self.items_cd=0

        self.references_names = 0
        self.references_cd = 0

        self.cde_list = []
        self.cde_stats_size={}
        self.files_cde_errors_quant = {}
        self.cde_errors_quant_all = 0
        self.cde_stats_time_all = 0

        self.zipinfo = {}

        self.scanning_time=0

        self.compression_level=0

        self.creation_os,self.creation_host = f'{platform_system()} {platform_release()}',platform_node()

        self.compression_time = {}
        self.compression_time['filestructure']=0
        self.compression_time['filenames']=0
        self.compression_time['customdata']=0

        self.history_stack=[ (CREATION_CODE,int(time())) ]
