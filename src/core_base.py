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
from os import cpu_count,scandir,stat,sep,name as os_name,remove as os_remove,replace as os_replace,environ
from os.path import abspath,normpath,basename,dirname,exists as path_exists,join as path_join

from zipfile import ZipFile
from io import BytesIO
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
from zstandard import ZstdCompressor,ZstdCompressionParameters,ZstdDecompressor,train_dictionary
from pympler.asizeof import asizeof
from send2trash import send2trash as send2trash_delete
from unicodedata import normalize, combining
from psutil import disk_usage

from dateparser import parse as parse_datetime

from common import *

PARAM_INDICATOR_SIGN = '%'

DATA_FORMAT_VERSION_OLD='0019'
DATA_FORMAT_VERSION_OLDER='0021'
DATA_FORMAT_VERSION_PREVIOUS='0022'
DATA_FORMAT_VERSION_PREVIOUS_LAYOUT='0023'
DATA_FORMAT_VERSION_PREVIOUS_FORMAT='0024'
DATA_FORMAT_VERSION_PREVIOUS_HEADER='0025'
DATA_FORMAT_VERSION_PREVIOUS_CACHE='0026'
DATA_FORMAT_VERSION_PREVIOUS_INFO='0027'
DATA_FORMAT_VERSION='0028'
DATA_FORMAT_VERSION_CURRENT_LAYOUT=(DATA_FORMAT_VERSION_OLDER,DATA_FORMAT_VERSION_PREVIOUS,DATA_FORMAT_VERSION_PREVIOUS_LAYOUT,DATA_FORMAT_VERSION_PREVIOUS_FORMAT,DATA_FORMAT_VERSION_PREVIOUS_HEADER,DATA_FORMAT_VERSION_PREVIOUS_CACHE,DATA_FORMAT_VERSION_PREVIOUS_INFO,DATA_FORMAT_VERSION)
DATA_FORMAT_VERSION_DIRECT_READ=(DATA_FORMAT_VERSION_PREVIOUS_HEADER,DATA_FORMAT_VERSION_PREVIOUS_CACHE,DATA_FORMAT_VERSION_PREVIOUS_INFO,DATA_FORMAT_VERSION)
ZSTD_MAX_COMPRESSION_LEVEL=22
ZSTD_COMPRESSION_JOB_SIZE=2*1024*1024
ZSTD_COMPRESSION_PROGRESS_SIZE=1024*1024
ZSTD_COMPRESSION_PROGRESS_POLL_INTERVAL=0.02
ZSTD_COMPRESSION_PROGRESS_WINDOW_LOG=23
ZSTD_COMPRESSION_PROGRESS_SEGMENT_SIZE=1<<ZSTD_COMPRESSION_PROGRESS_WINDOW_LOG
ZSTD_COMPRESSION_PENDING_LIMIT=min(8,max(4,cpu_count() or 1))*ZSTD_COMPRESSION_PROGRESS_SEGMENT_SIZE
RECORD_PACK_BATCH_SIZE=65536


class CompressionCancelledError(RuntimeError):
    """Raised when record compression is cooperatively cancelled."""


def make_zstd_compressor(level,threads=-1,max_window_log=None):
    compression_options={
        'threads':threads,
        'job_size':ZSTD_COMPRESSION_JOB_SIZE,
    }
    compression_params=ZstdCompressionParameters.from_level(
        level,
        **compression_options,
    )
    if max_window_log is not None and compression_params.window_log>max_window_log:
        compression_options['window_log']=max_window_log
        compression_params=ZstdCompressionParameters.from_level(level,**compression_options)
    return ZstdCompressor(compression_params=compression_params)


def compress_zstd_data(compressor,data,progress_callback=None,cancel_check=None):
    """Compress one frame and report input consumed by the compressor."""
    data_size=len(data)
    data_view=memoryview(data)
    output=BytesIO()
    last_progress=-1

    def report_progress(current,complete=False):
        nonlocal last_progress
        current=min(data_size,max(0,int(current)))
        if progress_callback and (complete or current>last_progress):
            progress_callback(current,data_size,complete)
            last_progress=current

    if progress_callback:
        report_progress(0)
    frame_progression=getattr(compressor,'frame_progression',None)
    cancelled=False
    try:
        stream=compressor.stream_writer(
            output,
            size=data_size,
            write_size=ZSTD_COMPRESSION_PROGRESS_SIZE,
            closefd=False,
        )
        try:
            for start in range(0,data_size,ZSTD_COMPRESSION_JOB_SIZE):
                end=min(start+ZSTD_COMPRESSION_JOB_SIZE,data_size)
                stream.write(data_view[start:end])
                if frame_progression and progress_callback:
                    consumed=min(data_size,int(frame_progression()[1]))
                    report_progress(consumed)
                    while end-consumed>ZSTD_COMPRESSION_PENDING_LIMIT:
                        if cancel_check and cancel_check():
                            cancelled=True
                            break
                        sleep(ZSTD_COMPRESSION_PROGRESS_POLL_INTERVAL)
                        consumed=min(data_size,int(frame_progression()[1]))
                        report_progress(consumed)
                    if cancelled:
                        break
                elif progress_callback:
                    report_progress(end)
                if cancel_check and cancel_check():
                    cancelled=True
                    break
        finally:
            if frame_progression and progress_callback:
                close_errors=[]

                def close_stream():
                    try:
                        stream.close()
                    except Exception as close_error:
                        close_errors.append(close_error)

                close_thread=Thread(target=close_stream)
                close_thread.start()
                while close_thread.is_alive():
                    consumed=min(data_size,int(frame_progression()[1]))
                    report_progress(consumed)
                    sleep(ZSTD_COMPRESSION_PROGRESS_POLL_INTERVAL)
                close_thread.join()
                if close_errors:
                    raise close_errors[0]
            else:
                stream.close()
    except Exception:
        if cancel_check and cancel_check():
            cancelled=True
        else:
            raise
    if cancelled:
        raise CompressionCancelledError('record compression was cancelled')
    if progress_callback:
        report_progress(data_size,True)
    return output.getvalue()

REPOS_INFO_FILE_OLD="repo.dat"
REPOS_INFO_FILE_LEGACY="librer_rep.dat"
REPOS_INFO_FILE="repository.json"

SCAN_JSON_FILE = 'librer.create.json'
SEARCH_DAT_FILE = 'librer.search.json'
IMPORT_JSON_FILE = 'librer.import.json'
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

        os_replace(temp_signal_file, signal_file)
        return True

    except Exception as se:
        print(f'subprocess signal error: {se}')
        return False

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

def compress_with_header_update(
    header,data,compression,datalabel,zip_file,write_raw=False,
    progress_callback=None,compressor=None,cancel_check=None,
    serialized_data=None,serialization_time=0,
):
    try:
        filelabel=datalabel if datalabel else "HEADER"
        tablabel=datalabel if datalabel else "header"

        data_to_pack=data
        if not datalabel and isinstance(data,dict):
            data_to_pack={key:value for key,value in data.items() if key not in occupancy_header_fields}

        t0 = perf_counter()
        data_ser_mp = serialized_data if serialized_data is not None else packb(data_to_pack)
        if write_raw or not datalabel:
            data_ser_compr=data_ser_mp
        else:
            data_ser_compr=compress_zstd_data(
                compressor or make_zstd_compressor(compression),
                data_ser_mp,
                progress_callback,
                cancel_check,
            )
        t1 = perf_counter()
        tdiff=serialization_time+(t1-t0)

        if not write_raw:
            header.compression_time[tablabel] = tdiff

        if not datalabel:
            unpacked=unpackb(data_ser_compr,strict_map_key=False)
            #print('save-unpacked:',tablabel,unpacked)

        if write_raw:
            zip_file.writestr(filelabel + ".msgpack",data_ser_mp)
            if isinstance(data_to_pack,dict):
                debug_text='\n'.join(f'{key}: {value}' for key,value in data_to_pack.items())
            else:
                debug_text='\n'.join(str(value) for value in data_to_pack)
            zip_file.writestr(filelabel + ".txt",debug_text)
        else:
            zip_file.writestr(filelabel,data_ser_compr)

    except CompressionCancelledError:
        raise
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

RECORD_FILE_EXTENSION='.librer'
RECORD_FILENAME_TIMESTAMP_RE=re_compile(r'^\d+(?:\.|$)')

def make_record_filename(record_name,how_made='record',directory=None):
    safe_name=safe_filename(str(record_name)).strip('.') or 'record'
    filename=f'{safe_name}{RECORD_FILE_EXTENSION}'
    if directory is None or not path_exists(path_join(directory,filename)):
        return filename

    safe_how_made=safe_filename(str(how_made)).strip('.') or 'record'
    timestamp=str(int(time()))
    index=1
    while True:
        filename=(
            f'{safe_name}.{timestamp}.{index}.{safe_how_made}'
            f'{RECORD_FILE_EXTENSION}'
        )
        if not path_exists(path_join(directory,filename)):
            return filename
        index+=1

def next_history_timestamp(history_stack):
    timestamp=int(time())
    for entry in history_stack:
        if isinstance(entry,(tuple,list)) and len(entry)>1:
            try:
                timestamp=max(timestamp,int(entry[1])+1)
            except (TypeError,ValueError,OverflowError):
                continue
    return timestamp

CREATION_CODE = 0
EXPORT_CODE = 1
IMPORT_CODE = 2
REPACK_CODE = 3

hist_code_2_str={CREATION_CODE:'creation ',EXPORT_CODE:'export   ',IMPORT_CODE:'import   ',REPACK_CODE:'repack   '}

record_filesystem_components=(
    ("names","fs_names"),
    ("codes","fs_codes"),
    ("sizes","fs_sizes"),
    ("mtimes","fs_times"),
    ("parents","fs_parents"),
)
record_data_components=record_filesystem_components + (("cd_indexes","cd_indexes"),)
record_data_fields=tuple(component_name for component_name,_ in record_data_components)
record_data_attributes=tuple(attribute_name for _,attribute_name in record_data_components)
record_component_legacy_names={
    "names":("fs_names",),
    "codes":("fs_codes",),
    "sizes":("fs_sizes",),
    "mtimes":("times","fs_times"),
    "parents":("fs_parents",),
    "cd_indexes":("fs_cd_nrs",),
    "cd":("customdata",),
}
occupancy_header_fields=("zipinfo","ext_stats","ext_stats_size","record_size","cd_size","cd_refs")
header_basic_fields=(
    'label','scan_path','creation_time','rid','quant_files','quant_folders','scanned_size','free',
    'creation_os','creation_host','compression_level','items_names','items_cd',
)
obsolete_header_fields={'references_names','references_cd','cde_size_extracted'}

def record_component_name(zip_file,component_name):
    names=set(zip_file.namelist())
    if component_name in names:
        return component_name
    return next((legacy_name for legacy_name in record_component_legacy_names.get(component_name,()) if legacy_name in names),None)

def record_header_column_totals(header):
    if not getattr(header,'items_cd',0):
        return 0,0

    totals=[]
    for stats_field,cache_field in (
        ('cde_stats_size','cd_size'),
        ('cde_stats_refs','cd_refs'),
    ):
        stats=getattr(header,stats_field,None)
        if isinstance(stats,dict) and stats:
            total=sum(
                value
                for value in stats.values()
                if type(value) is int and value>=0
            )
        else:
            cached_total=getattr(header,cache_field,-1)
            total=cached_total if type(cached_total) is int and cached_total>=0 else -1
        totals.append(total)
    return tuple(totals)

def record_header_cache_stat_data(stat_result):
    return {
        'mtime_ns':stat_result.st_mtime_ns,
        'ctime_ns':stat_result.st_ctime_ns,
        'file_id':getattr(stat_result,'st_ino',0),
        'record_size':stat_result.st_size,
    }

def record_header_cache_data(record):
    header_parts=getattr(record,'_record_header_parts',None)
    if (
        not isinstance(header_parts,tuple)
        or len(header_parts)!=2
        or not isinstance(header_parts[0],dict)
    ):
        header_parts=header_data_parts(record.header)
    cd_size,cd_refs=record_header_column_totals(record.header)
    if record.header.items_cd and (
        cd_size<0
        or (cd_size==0 and not getattr(record,'_loaded_header_from_cache',False))
    ):
        measured_size=record._measure_customdata_entries_size()
        cd_size=measured_size if type(measured_size) is int and measured_size>=0 else -1
        record.header.cd_size=cd_size
    if record.header.items_cd and (
        cd_refs<0
        or (cd_refs==0 and not getattr(record,'_loaded_header_from_cache',False))
    ):
        filesystem_was_loaded=record.decompressed_filestructure
        try:
            if filesystem_was_loaded or record.decompress_filestructure():
                cd_refs=len(record.cd_indexes)
            else:
                cd_refs=-1
        finally:
            if not filesystem_was_loaded:
                record.unload_filestructure()
        record.header.cd_refs=cd_refs
    return {
        'header':dict(header_parts[0]),
        'cd_size':cd_size,
        'cd_refs':cd_refs,
    }

def normalize_cd_indexes(index_data):
    if isinstance(index_data,dict):
        return {int(fs_index):cd_index for fs_index,cd_index in index_data.items() if cd_index is not None}
    return {fs_index:cd_index for fs_index,cd_index in enumerate(index_data) if cd_index is not None}

def record_data_to_tuples(data):
    if isinstance(data,(list,tuple)):
        return tuple(record_data_to_tuples(item) for item in data)
    if isinstance(data,dict):
        return {
            key:record_data_to_tuples(value)
            for key,value in data.items()
        }
    return data

def filesystem_data_has_root(filesystem_data):
    names=filesystem_data['names']
    parents=filesystem_data['parents']
    return bool(names) and names[0]=='' and parents[0]<0

def filesystem_data_without_root(filesystem_data):
    names=tuple(filesystem_data['names'])
    codes=tuple(filesystem_data['codes'])
    sizes=tuple(filesystem_data['sizes'])
    mtimes=tuple(filesystem_data['mtimes'])
    parents=tuple(filesystem_data['parents'])
    cd_indexes=normalize_cd_indexes(filesystem_data['cd_indexes'])
    if not filesystem_data_has_root(filesystem_data):
        return {'names':names,'codes':codes,'sizes':sizes,'mtimes':mtimes,'parents':parents,'cd_indexes':cd_indexes}
    return {
        'names':names[1:],
        'codes':codes[1:],
        'sizes':sizes[1:],
        'mtimes':mtimes[1:],
        'parents':tuple(-1 if parent==0 else parent-1 for parent in parents[1:]),
        'cd_indexes':{fs_index-1:cd_index for fs_index,cd_index in cd_indexes.items() if fs_index>0},
    }

def filesystem_data_with_root(filesystem_data):
    if filesystem_data_has_root(filesystem_data):
        return {
            'names':tuple(filesystem_data['names']),
            'codes':tuple(filesystem_data['codes']),
            'sizes':tuple(filesystem_data['sizes']),
            'mtimes':tuple(filesystem_data['mtimes']),
            'parents':tuple(filesystem_data['parents']),
            'cd_indexes':normalize_cd_indexes(filesystem_data['cd_indexes']),
        }
    filesystem_data=filesystem_data_without_root(filesystem_data)
    names=filesystem_data['names']
    root_code=LUT_encode[(True,False,False,False,False,bool(names),False,False,False,False)]
    return {
        'names':('',)+tuple(names),
        'codes':(root_code,)+tuple(filesystem_data['codes']),
        'sizes':(0,)+tuple(filesystem_data['sizes']),
        'mtimes':(0,)+tuple(filesystem_data['mtimes']),
        'parents':(-1,)+tuple(0 if parent<0 else parent+1 for parent in filesystem_data['parents']),
        'cd_indexes':{fs_index+1:cd_index for fs_index,cd_index in filesystem_data['cd_indexes'].items()},
    }

def normalize_header_component_names(header):
    header_data=getattr(header,'__dict__',None)
    if isinstance(header_data,dict) and 'sum_size' in header_data:
        legacy_size=header_data.pop('sum_size')
        header_data['scanned_size']=legacy_size

    compression_time=getattr(header,'compression_time',None)
    if isinstance(compression_time,dict):
        for new_name,old_names in record_component_legacy_names.items():
            if new_name not in compression_time:
                for old_name in old_names:
                    if old_name in compression_time:
                        compression_time[new_name]=compression_time[old_name]
                        break
            for old_name in old_names:
                compression_time.pop(old_name,None)
        if getattr(header,'data_format_version',None) in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
            compression_time.pop('filestructure',None)
            compression_time.pop('filenames',None)
        else:
            compression_time.setdefault('filestructure',0)
            compression_time.setdefault('filenames',0)

def read_record_header_parts(zip_file):
    archive_names=set(zip_file.namelist())
    versioned_header_names={
        f'header.{version}'
        for version in (DATA_FORMAT_VERSION_OLD,*DATA_FORMAT_VERSION_CURRENT_LAYOUT)
    }
    versioned_header=next(
        (name for name in archive_names if name in versioned_header_names),
        None,
    )
    if versioned_header:
        serialized=ZstdDecompressor().decompress(zip_file.read(versioned_header))
        decoded=unpackb(serialized,strict_map_key=False)
        version=versioned_header.split('.',1)[1]
        if (
            isinstance(decoded,dict)
            and isinstance(decoded.get('header'),dict)
            and isinstance(decoded.get('info'),dict)
        ):
            header=dict(decoded['header'])
            header['data_format_version']=version
            header_info=dict(decoded['info'])
            header_info.pop('data_format_version',None)
            return header,header_info,versioned_header
        if 'info' in archive_names:
            info_serialized=ZstdDecompressor().decompress(zip_file.read('info'))
            header_info=unpackb(info_serialized,strict_map_key=False)
        elif 'HEADER_INFO' in archive_names:
            header_info=unpackb(zip_file.read('HEADER_INFO'),strict_map_key=False)
        else:
            header_info={}
        if isinstance(header_info,dict):
            header_info=dict(header_info)
            header_info.pop('data_format_version',None)
        if isinstance(decoded,dict):
            decoded=dict(decoded)
            decoded['data_format_version']=version
        return decoded,header_info,versioned_header
    if 'HEADER' in archive_names:
        header=unpackb(zip_file.read('HEADER'),strict_map_key=False)
        if 'info' in archive_names:
            info_serialized=ZstdDecompressor().decompress(zip_file.read('info'))
            header_info=unpackb(info_serialized,strict_map_key=False)
        elif 'HEADER_INFO' in archive_names:
            header_info=unpackb(zip_file.read('HEADER_INFO'),strict_map_key=False)
        else:
            header_info={}
        return header,header_info,'HEADER'
    if 'header' in archive_names:
        serialized=ZstdDecompressor().decompress(zip_file.read('header'))
        return loads(serialized),{},'header'
    raise KeyError('record header component is missing')

def read_record_header(zip_file):
    header,_header_info,component_name=read_record_header_parts(zip_file)
    return header,component_name

def read_record_header_info(zip_file):
    archive_names=set(zip_file.namelist())
    has_versioned_header=any(
        name==f'header.{version}'
        for name in archive_names
        for version in (DATA_FORMAT_VERSION_OLD,*DATA_FORMAT_VERSION_CURRENT_LAYOUT)
    )
    if 'info' in archive_names or has_versioned_header:
        _header,header_info,component_name=read_record_header_parts(zip_file)
        return header_info,component_name
    if 'HEADER_INFO' in archive_names:
        return unpackb(zip_file.read('HEADER_INFO'),strict_map_key=False),'HEADER_INFO'
    raise KeyError('record header info component is missing')

def copy_current_record_components(source_zip,target_zip,header,progress_callback=None,cancel_check=None):
    normalize_header_component_names(header)
    header.compression_time.setdefault('cd_indexes',0)
    header.compression_time.setdefault('cd',0)

    filesystem_data={}
    for component_name,_attribute_name in record_filesystem_components:
        source_name=record_component_name(source_zip,component_name) or component_name
        serialized=ZstdDecompressor().decompress(source_zip.read(source_name))
        filesystem_data[component_name]=unpackb(serialized,strict_map_key=False)

    index_component=record_component_name(source_zip,'cd_indexes')
    filesystem_data['cd_indexes']=unpackb(
        ZstdDecompressor().decompress(source_zip.read(index_component)),
        strict_map_key=False,
    ) if index_component else {}
    filesystem_data=filesystem_data_without_root(filesystem_data)
    compressor=make_zstd_compressor(
        header.compression_level,
        max_window_log=ZSTD_COMPRESSION_PROGRESS_WINDOW_LOG,
    )

    def report_compression(component_name,current_input,total_input,complete):
        percent=(current_input*100/total_input) if total_input else (100 if complete else 0)
        progress_callback(
            f'Compressing {component_name}\n'
            f'{bytes_to_str(current_input)} / {bytes_to_str(total_input)} ({percent:.1f}%)'
        )

    for component_name,_attribute_name in record_filesystem_components:
        if progress_callback:
            progress_callback(f'Serializing {component_name} ...')
        start_time=perf_counter()
        serialized=packb(filesystem_data[component_name])
        compressed=compress_zstd_data(
            compressor,
            serialized,
            (lambda current_input,total_input,complete: report_compression(
                component_name,current_input,total_input,complete
            )) if progress_callback else None,
            cancel_check,
        )
        target_zip.writestr(component_name,compressed)
        header.compression_time[component_name]=perf_counter()-start_time

    cd_component=record_component_name(source_zip,'cd')
    if header.items_cd:
        if progress_callback:
            progress_callback('Serializing cd_indexes ...')
        start_time=perf_counter()
        serialized=packb(filesystem_data['cd_indexes'])
        compressed=compress_zstd_data(
            compressor,
            serialized,
            (lambda current_input,total_input,complete: report_compression(
                'cd_indexes',current_input,total_input,complete
            )) if progress_callback else None,
            cancel_check,
        )
        target_zip.writestr('cd_indexes',compressed)
        header.compression_time['cd_indexes']=perf_counter()-start_time
        if not cd_component:
            raise KeyError('record custom data component is missing')
        if progress_callback:
            progress_callback('Copying custom data ...')
        target_zip.writestr('cd',source_zip.read(cd_component))
    else:
        header.compression_time.pop('cd_indexes',None)
        header.compression_time['cd']=0

    normalize_header_component_names(header)

def header_data_parts(header):
    normalize_header_component_names(header)
    header_data=header.__dict__
    header_basic={key:value for key,value in header_data.items() if key in header_basic_fields}
    header_info={
        key:value for key,value in header_data.items()
        if key not in header_basic_fields
        and key not in occupancy_header_fields
        and key not in obsolete_header_fields
        and key!='data_format_version'
    }
    return header_basic,header_info

def write_record_headers(zip_file,header,diagnostic_json=False):
    normalize_header_component_names(header)
    header_basic,header_info=header_data_parts(header)
    if diagnostic_json:
        zip_file.writestr(
            f'header.{header.data_format_version}.json',
            json_dumps(
                {'header':header_basic,'info':header_info},
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            ),
        )
    else:
        compressor=ZstdCompressor()
        zip_file.writestr(
            f'header.{header.data_format_version}',
            compressor.compress(packb({'header':header_basic,'info':header_info})),
        )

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
        self.scanned_size = 0
        self.free = -1
        self.record_size = -1
        self.cd_size = -1
        self.cd_refs = -1
        self.data_format_version=DATA_FORMAT_VERSION

        self.files_cde_size = 0
        self.files_cde_size_sum = 0
        self.files_cde_quant = 0
        self.files_cde_quant_sum = 0

        self.items_names=0
        self.items_cd=0

        self.cde_list = []
        self.cde_stats_size={}
        self.cde_stats_refs={}
        self.files_cde_errors_quant = {}
        self.cde_errors_quant_all = 0
        self.cde_stats_time_all = 0

        self.scanning_time=0

        self.compression_level=0

        self.creation_os,self.creation_host = f'{platform_system()} {platform_release()}',platform_node()

        self.compression_time = {}
        self.compression_time['cd']=0

        self.history_stack=[ (CREATION_CODE,int(time())) ]

    @property
    def sum_size(self):
        return self.scanned_size

    @sum_size.setter
    def sum_size(self,value):
        self.scanned_size=value
