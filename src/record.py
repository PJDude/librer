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

import sys
import logging

from base64 import b64encode
from locale import getlocale
from os import environ,name as os_name,remove,replace as os_replace
from os.path import exists as path_exists
from os.path import abspath,basename,dirname,isdir,join as path_join,splitext
from tempfile import NamedTemporaryFile
from textwrap import indent as text_indent
from zipfile import ZipFile

from gc import disable as gc_disable

from argparse import ArgumentParser,RawTextHelpFormatter

from time import sleep,perf_counter,time

from threading import Thread

from re import compile as re_compile,IGNORECASE,MULTILINE,DOTALL
from fnmatch import translate
from difflib import SequenceMatcher

from json import dumps as json_dumps, load as json_load
from msgpack import unpackb

from collections import deque

from core import *
from core_base import CompressionCancelledError
from core_record import PackCancelledError
from text import LANGUAGES

_cli_languages=LANGUAGES()
_language_hint=environ.get('LIBRER_LANGUAGE') or getlocale()[0] or ''
_language_code=_language_hint.split('.',1)[0].replace('-','_').casefold()
_language_base_code=_language_code.split('_',1)[0]
for _language_name,_supported_code in _cli_languages.lang_dict.items():
    _supported_code=_supported_code.replace('-','_').casefold()
    if (
        _language_hint.casefold().startswith(_language_name.casefold())
        or _language_code==_supported_code
        or _language_base_code==_supported_code.split('_',1)[0]
    ):
        _cli_languages.set(_language_name)
        break

def _tr(text):
    return _cli_languages.STR(text)

sys.stdout.reconfigure(encoding='utf-8')

def parse_args(ver):
    parser = ArgumentParser(
        formatter_class=RawTextHelpFormatter,
        prog='record.exe' if os_name=='nt' else 'record',
        description=(
            f'librer record version {ver}\n'
            f'{_tr("Command-line tools for creating, searching, decoding, and importing records.")}\n\n'
            'Copyright (c) 2023-2025 Piotr Jochymek\n'
            'https://github.com/PJDude/librer'
        ),
    )
    commands=parser.add_subparsers(
        title=_tr('Commands'),
        dest='command',
        required=True,
    )

    create_parser=commands.add_parser(
        'create',
        help=_tr('scan a path and create a Librer record'),
        description=_tr('Create a record by scanning the path configured in the communication directory.'),
        usage='%(prog)s RECORD_PATH COMM_DIR',
        formatter_class=RawTextHelpFormatter,
        epilog=f'{_tr("Example:")}\n  record create /records/photos.librer /tmp/librer-job',
    )
    create_parser.add_argument('file',metavar='RECORD_PATH',help=_tr('output Librer record path'))
    create_parser.add_argument('comm_dir',metavar='COMM_DIR',help=_tr('directory containing librer.create.json and the abort signal'))

    search_parser=commands.add_parser(
        'search',
        help=_tr('search a Librer record'),
        description=_tr('Search one record using parameters from librer.search.json in the communication directory.'),
        usage='%(prog)s RECORD_PATH COMM_DIR',
        formatter_class=RawTextHelpFormatter,
        epilog=f'{_tr("Example:")}\n  record search /records/photos.librer /tmp/librer-job',
    )
    search_parser.add_argument('file',metavar='RECORD_PATH',help=_tr('record to search'))
    search_parser.add_argument('comm_dir',metavar='COMM_DIR',help=_tr('directory containing librer.search.json and the abort signal'))

    search_batch_parser=commands.add_parser(
        'search-batch',
        help=_tr('search multiple Librer records in one process'),
        description=_tr('Search records sequentially using parameters and record paths from the communication directory.'),
        usage='%(prog)s COMM_DIR',
        formatter_class=RawTextHelpFormatter,
        epilog=f'{_tr("Example:")}\n  record search-batch /tmp/librer-search-worker',
    )
    search_batch_parser.add_argument('comm_dir',metavar='COMM_DIR',help=_tr('directory containing librer.search.json and the abort signal'))

    decode_parser=commands.add_parser(
        'decode',
        help=_tr('convert a record into readable JSON'),
        description=_tr('Decode the record header, filesystem entries, and custom data into an indented UTF-8 JSON document.'),
        usage='%(prog)s RECORD_PATH [COMM_DIR] [--output JSON_PATH]',
        formatter_class=RawTextHelpFormatter,
        epilog=(
            f'{_tr("By default, writes RECORD_PATH.json next to the source record.")}\n'
            f'{_tr("Example:")}\n'
            '  record decode /records/photos.librer --output /tmp/photos.json'
        ),
    )
    decode_parser.add_argument('file',metavar='RECORD_PATH',help=_tr('record to decode'))
    decode_parser.add_argument('comm_dir',metavar='COMM_DIR',nargs='?',default='',help=_tr('optional internal communication directory'))
    decode_parser.add_argument('--output',metavar='JSON_PATH',help=_tr('JSON output path (default: RECORD_PATH.json)'))

    import_parser=commands.add_parser(
        'import',
        help=_tr('import a Librer record, converting older supported versions'),
        description=_tr('Copy a Librer record into a destination path and append an import event to its history.'),
        usage='%(prog)s SOURCE_RECORD --output DEST_RECORD [COMM_DIR]',
        formatter_class=RawTextHelpFormatter,
        epilog=f'{_tr("Example:")}\n  record import /incoming/photos.librer --output /records/photos.librer',
    )
    import_parser.add_argument('file',metavar='SOURCE_RECORD',help=_tr('source Librer record'))
    import_parser.add_argument('comm_dir',metavar='COMM_DIR',nargs='?',default='',help=_tr('optional internal communication directory'))
    import_parser.add_argument('--output',required=True,metavar='DEST_RECORD',help=_tr('destination record path; must not already exist'))

    foreign_commands=(
        (
            'import-vvv',
            'import a VVV pipe-delimited CSV catalog',
            'Import every volume found in a VVV CSV file as a separate record.',
            'CSV_PATH',
            'VVV CSV catalog to import',
            'record import-vvv /incoming/catalog.csv --output-dir /records --compression 9',
            False,
        ),
        (
            'import-cathy',
            'import a Cathy CAF catalog',
            'Import one Cathy CAF catalog into a Librer record.',
            'CAF_PATH',
            'Cathy CAF catalog to import',
            'record import-cathy /incoming/archive.caf --output-dir /records --compression 12 --label Archive',
            True,
        ),
        (
            'import-wii',
            'import a Where Is It? XML report',
            'Import one Where Is It? XML report into a Librer record.',
            'XML_PATH',
            'Where Is It? XML report to import',
            'record import-wii /incoming/report.xml --output-dir /records --compression 12 --label Archive',
            True,
        ),
    )
    for name,help_text,description,file_metavar,file_help,example,supports_label in foreign_commands:
        command_parser=commands.add_parser(
            name,
            help=_tr(help_text),
            description=_tr(description),
            usage=(
                f'%(prog)s {file_metavar} [--output-dir DIR] [--compression LEVEL]'
                + (' [--label LABEL]' if supports_label else '')
            ),
            formatter_class=RawTextHelpFormatter,
            epilog=f'{_tr("Example:")}\n  {example}',
        )
        command_parser.add_argument('file',metavar=file_metavar,help=_tr(file_help))
        command_parser.set_defaults(comm_dir='')
        command_parser.add_argument('--output-dir',metavar='DIR',default='.',help=_tr('destination directory (default: current directory)'))
        if supports_label:
            command_parser.add_argument('--label',metavar='LABEL',help=_tr('override the generated record label'))
        command_parser.add_argument('--compression',metavar='LEVEL',type=int,default=9,help=_tr('compression level from 0 to 22 (default: 9)'))

    import_job_parser=commands.add_parser(
        'import-job',
        aliases=['import-foreign'],
        help=_tr('run an import job configured in a communication directory'),
        description=_tr('Run a Librer record import job using librer.import.json in the communication directory.'),
        usage='%(prog)s COMM_DIR',
        formatter_class=RawTextHelpFormatter,
        epilog=f'{_tr("Example:")}\n  record import-foreign /tmp/librer-job',
    )
    import_job_parser.add_argument('comm_dir',metavar='COMM_DIR',help=_tr('directory containing librer.import.json and the abort signal'))

    parser.epilog='\n\n'.join(
        '\n'.join(
            line if line.startswith('usage:') or not line.strip()
            else text_indent(line,'  ')
            for line in command_parser.format_help().rstrip().splitlines()
        )
        for command_parser in commands.choices.values()
    )

    return parser.parse_args()

def search_params_check(self,
        size_min,size_max,
        search_filename_search_kind,name_expr,name_case_sens,
        search_cd_search_kind,cd_expr,cd_case_sens,
        filename_fuzzy_threshold,cd_fuzzy_threshold,
        type_folders,type_files):

    if search_filename_search_kind == 'fuzzy':
        if name_expr:
            try:
                float(filename_fuzzy_threshold)
            except ValueError:
                return f"wrong threshold value:{filename_fuzzy_threshold}"
        else:
            return "empty file expression"

    if search_cd_search_kind == 'fuzzy':
        if cd_expr:
            try:
                float(cd_fuzzy_threshold)
            except ValueError:
                return f"wrong threshold value:{cd_fuzzy_threshold}"
        else:
            return "empty cd expression"

    return None

stdout_data_queue=deque()
stdout_data_queue_append = stdout_data_queue.append

def print_func(data,always=False):
    stdout_data_queue_append( (data,always) )

def print_func_always(data):
    print_func(data,True)

abort_list=[False,False]

def caretaker(signal_file):
    stdout_data_queue_get = stdout_data_queue.popleft

    next_signal_file_check=0
    next_time_print=0

    global abort_list

    print_min_time_period=0.1
    compression_print_min_time_period=0.02
    signal_file_check_period=0.5
    last_data_not_printed=None

    sys_stdout_flush = sys.stdout.flush
    lines_non_stop=0

    json_dumps_loc = json_dumps
    stdout_data_queue_loc = stdout_data_queue
    path_exists_loc = path_exists

    def flush_last_data_not_printed(flush):
        nonlocal last_data_not_printed
        if last_data_not_printed:
            print(json_dumps_loc(last_data_not_printed),flush=flush)
            last_data_not_printed=None

    while True:
        now=perf_counter()
        now_grater_than_next_time_print = bool(now>next_time_print)

        if stdout_data_queue_loc:
            data,always=stdout_data_queue_get()

            if data==True:
                break

            is_compression_progress=(
                isinstance(data,(tuple,list))
                and len(data)>1
                and data[0]=='compression'
                and data[1] in ('start','progress')
            )
            min_time_period=(
                compression_print_min_time_period
                if is_compression_progress else print_min_time_period
            )

            if always:
                flush_last_data_not_printed(False)

            if always or now_grater_than_next_time_print:
                print(json_dumps_loc(data),flush=True)
                next_time_print=now+min_time_period
                lines_non_stop+=1
                last_data_not_printed=None
            else:
                last_data_not_printed=data

            if lines_non_stop<128:
                continue

        lines_non_stop=0

        if now_grater_than_next_time_print:
            flush_last_data_not_printed(True)

        if signal_file and now>next_signal_file_check:
            next_signal_file_check=now+signal_file_check_period
            if path_exists_loc(signal_file):
                try:
                    with open(signal_file,'r') as sf:
                        got_int = int(sf.read().strip())
                        print_info(f'got abort int:{got_int}')
                        abort_list[got_int]=True
                    remove(signal_file)

                except Exception as pe:
                    print_info(f'check_abort error:{pe}')

        sleep(0.001)

    sys.exit(0) #thread

def print_info(*args):
    print('#',*args)

def search_parameters_from_dict(search_dict):
    size_min=search_dict['size_min']
    size_max=search_dict['size_max']
    timestamp_min=search_dict['t_min']
    timestamp_max=search_dict['t_max']
    # Older search-worker requests used find_* keys; keep accepting them.
    filename_search_kind=search_dict.get('search_filename_search_kind')
    if filename_search_kind is None:
        filename_search_kind=search_dict['find_filename_search_kind']
    name_expr=search_dict['name_expr']
    name_case_sens=search_dict['name_case_sens']
    cd_search_kind=search_dict.get('search_cd_search_kind')
    if cd_search_kind is None:
        cd_search_kind=search_dict['find_cd_search_kind']
    cd_expr=search_dict['cd_expr']
    cd_case_sens=search_dict['cd_case_sens']
    filename_fuzzy_threshold=float(search_dict['filename_fuzzy_threshold'])
    cd_fuzzy_threshold=float(search_dict['cd_fuzzy_threshold'])
    type_folders=bool(search_dict['type_folders'])
    type_files=bool(search_dict['type_files'])

    if filename_search_kind=='regexp':
        if error:=test_regexp(name_expr):
            raise ValueError(f'filename regular expression error: {error}')
        compiled_name=re_compile(name_expr)
        name_func_to_call=lambda value: compiled_name.match(value)
        name_search_kind='regexp'
    elif filename_search_kind=='glob':
        flags=0 if name_case_sens else IGNORECASE
        compiled_name=re_compile(translate(name_expr),flags)
        name_func_to_call=lambda value: compiled_name.match(value)
        name_search_kind='glob'
    elif filename_search_kind=='fuzzy':
        name_func_to_call=lambda value: bool(
            SequenceMatcher(None,name_expr,value).ratio()>filename_fuzzy_threshold
        )
        name_search_kind='fuzzy'
    elif filename_search_kind=='error':
        name_func_to_call=None
        name_search_kind='error'
    else:
        name_func_to_call=None
        name_search_kind='dont'

    if cd_search_kind=='regexp':
        if error:=test_regexp(cd_expr):
            raise ValueError(f'custom data regular expression error: {error}')
        compiled_cd=re_compile(cd_expr,MULTILINE|DOTALL)
        cd_func_to_call=lambda value: compiled_cd.match(value)
    elif cd_search_kind=='glob':
        flags=MULTILINE|DOTALL
        if not cd_case_sens:
            flags|=IGNORECASE
        compiled_cd=re_compile(translate(cd_expr),flags)
        cd_func_to_call=lambda value: compiled_cd.match(value)
    elif cd_search_kind=='fuzzy':
        cd_func_to_call=lambda value: bool(
            SequenceMatcher(None,cd_expr,value).ratio()>cd_fuzzy_threshold
        )
    else:
        cd_func_to_call=None

    return (
        size_min,size_max,timestamp_min,timestamp_max,
        name_search_kind,name_func_to_call,
        cd_search_kind,cd_func_to_call,type_folders,type_files,
    )

def emit_search_event(event):
    print_func({'protocol':1,**event},True)

def search_one_record(record_path,search_parameters):
    record=LibrerRecord()
    error=None
    aborted=False
    try:
        load_error=record.load(record_path)
        if load_error:
            raise ValueError(f'load error: {load_error}')
        if not record.decompress_filestructure():
            raise ValueError('cannot decompress record filesystem')

        total=len(record.fs_names)
        emit_search_event({
            'type':'record-start',
            'record':record_path,
            'total':total,
        })

        size_min,size_max,timestamp_min,timestamp_max,name_search_kind,name_func_to_call,cd_search_kind,cd_func_to_call,type_folders,type_files=search_parameters

        if cd_search_kind!='dont' and not record.decompressed_customdata:
            record.decompress_customdata()

        def emit_result(result):
            if len(result)>1:
                progress,index,size,mtime,path_tuple=result
                emit_search_event({
                    'type':'result',
                    'record':record_path,
                    'progress':progress,
                    'index':index,
                    'size':size,
                    'mtime':mtime,
                    'path':path_tuple,
                })

        def emit_progress(current,current_total):
            emit_search_event({
                'type':'progress',
                'record':record_path,
                'current':current,
                'total':current_total,
            })

        aborted=record.search_items(
            emit_result,
            size_min,size_max,
            timestamp_min,timestamp_max,
            name_search_kind,name_func_to_call,
            cd_search_kind,cd_func_to_call,
            type_folders,type_files,
            print_info,
            progress_callback=emit_progress,
            cancel_check=lambda:bool(abort_list[0]),
        )
    except Exception as search_error:
        error=str(search_error)
    finally:
        if record.decompressed_customdata:
            try:
                record.unload_customdata()
            except Exception as unload_error:
                error=error or f'custom data unload error: {unload_error}'
        if record.decompressed_filestructure:
            try:
                record.unload_filestructure()
            except Exception as unload_error:
                error=error or f'filesystem unload error: {unload_error}'

    if error:
        emit_search_event({
            'type':'record-error',
            'record':record_path,
            'message':error,
        })
    emit_search_event({
        'type':'record-done',
        'record':record_path,
        'success':error is None,
        'aborted':aborted or bool(abort_list[0]),
        'message':error,
    })
    return error,aborted

def run_search_batch(comm_dir):
    try:
        with open(path_join(comm_dir,SEARCH_DAT_FILE),'r') as search_file:
            search_dict=json_load(search_file)
        record_paths=search_dict.get('records')
        if not isinstance(record_paths,list) or any(
            not isinstance(record_path,str) or not record_path
            for record_path in record_paths
        ):
            raise ValueError('search request must contain a list of record paths')
        search_parameters=search_parameters_from_dict(search_dict)
    except Exception as request_error:
        message=f'search request error: {request_error}'
        emit_search_event({'type':'error','message':message})
        emit_search_event({
            'type':'done',
            'success':False,
            'aborted':bool(abort_list[0]),
            'message':message,
        })
        return 2

    errors=[]
    for record_path in record_paths:
        if abort_list[0]:
            emit_search_event({
                'type':'record-done',
                'record':record_path,
                'success':False,
                'aborted':True,
                'message':None,
            })
            continue
        error,_aborted=search_one_record(record_path,search_parameters)
        if error:
            errors.append((record_path,error))

    aborted=bool(abort_list[0])
    emit_search_event({
        'type':'done',
        'success':not errors and not aborted,
        'aborted':aborted,
        'errors':len(errors),
    })
    return 2 if errors else 0

def proper_exit(code):
    stdout_data_queue_append( (True,True) )
    caretaker_thread.join()
    sys.exit(code)

def to_json_compatible(value):
    if isinstance(value,dict):
        return {
            str(key):to_json_compatible(item)
            for key,item in value.items()
        }
    if isinstance(value,(tuple,list)):
        return [to_json_compatible(item) for item in value]
    if isinstance(value,bytes):
        try:
            return value.decode('utf-8')
        except UnicodeDecodeError:
            return {'encoding':'base64','data':b64encode(value).decode('ascii')}
    if value is None or isinstance(value,(str,int,float,bool)):
        return value
    raise TypeError(f'unsupported value for human-readable JSON: {type(value).__name__}')

def export_human_readable_record(record_path,output_path):
    record=LibrerRecord()
    if load_error:=record.load(record_path,allow_legacy=True):
        raise ValueError(load_error)
    if not record.load_header_info():
        raise ValueError('cannot read record header information')
    if not record.decompress_filestructure():
        raise ValueError('cannot decompress record filesystem')

    custom_data=[]
    if record.header.items_cd:
        with ZipFile(record.file_path,'r') as zip_file:
            component_name=record_component_name(zip_file,'cd')
            if not component_name:
                raise ValueError('custom data component is missing')
            custom_data,_stats=record._decode_component(zip_file,component_name)

    files=[]
    for index,(name,code,size,mtime,parent) in enumerate(zip(
        record.fs_names,
        record.fs_codes,
        record.fs_sizes,
        record.fs_times,
        record.fs_parents,
    )):
        (
            is_dir,is_file,is_symlink,is_bind,has_cd,has_files,
            cd_ok,cd_aborted,cd_empty,aux,
        )=LUT_decode[code]
        item_type='directory' if is_dir else 'file' if is_file else 'other'
        item={
            'index':index,
            'name':name,
            'path':list(record.index_to_path_tuple(index)),
            'type':item_type,
            'size':size,
            'mtime':mtime,
            'mtime_local':(
                strftime('%Y-%m-%d %H:%M:%S',localtime_catched(mtime))
                if mtime else None
            ),
            'parent_index':parent,
            'flags':{
                'symlink':is_symlink,
                'binding':is_bind,
                'has_custom_data':has_cd,
                'has_children':has_files,
                'custom_data_ok':cd_ok,
                'custom_data_aborted':cd_aborted,
                'custom_data_empty':cd_empty,
                'auxiliary':aux,
            },
        }
        if index in record.cd_indexes:
            item['custom_data_index']=record.cd_indexes[index]
        files.append(item)

    header=to_json_compatible(record.header.__dict__)
    if record.header.creation_time:
        header['creation_time_local']=strftime(
            '%Y-%m-%d %H:%M:%S',
            localtime_catched(record.header.creation_time),
        )

    document={
        'format':'librer-human-readable-v1',
        'source':abspath(record_path),
        'header':header,
        'filesystem':files,
        'custom_data':to_json_compatible(custom_data),
    }

    output_directory=dirname(abspath(output_path)) or '.'
    temporary_path=None
    try:
        with NamedTemporaryFile(
            mode='w',
            encoding='utf-8',
            newline='\n',
            dir=output_directory,
            prefix='.librer-human-readable.',
            suffix='.tmp',
            delete=False,
        ) as output_file:
            temporary_path=output_file.name
            output_file.write(json_dumps(
                document,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
                allow_nan=False,
            ))
            output_file.write('\n')
        os_replace(temporary_path,output_path)
    except Exception:
        if temporary_path and path_exists(temporary_path):
            remove(temporary_path)
        raise

def import_librer_record(record_path,output_path):
    if not path_exists(record_path):
        raise FileNotFoundError(record_path)
    if path_exists(output_path):
        raise FileExistsError(f'import destination already exists: {output_path}')

    output_created=False
    try:
        with ZipFile(record_path,'r') as source_zip:
            header_data,header_info,header_component=read_record_header_parts(source_zip)
            header=Header()
            if isinstance(header_data,dict):
                header.__dict__.update(header_data)
            else:
                header=header_data

            if header.data_format_version not in (
                *DATA_FORMAT_VERSION_CURRENT_LAYOUT,
                DATA_FORMAT_VERSION_OLD,
            ):
                raise ValueError(
                    f'unsupported record format: {header.data_format_version}'
                )

            current_format=(
                header_component!='header'
                and header.data_format_version==DATA_FORMAT_VERSION
            )
            imported_from=abspath(record_path)
            if current_format:
                header.__dict__.update(header_info)
                imported_header=deepcopy(header)
                imported_header.history_stack.append((
                    IMPORT_CODE,
                    next_history_timestamp(imported_header.history_stack),
                    imported_from,
                ))
                with ZipFile(output_path,'w') as destination_zip:
                    output_created=True
                    copy_current_record_components(
                        source_zip,
                        destination_zip,
                        imported_header,
                        progress_callback=lambda stage: print_func(
                            ('progress',stage),
                            True,
                        ),
                    )
                    write_record_headers(destination_zip,imported_header)
            else:
                record=LibrerRecord()
                if load_error:=record.load(record_path,allow_legacy=True):
                    raise ValueError(load_error)
                if not record.load_header_info():
                    raise ValueError('cannot read record header information')
                if not record.decompress_filestructure():
                    raise ValueError('cannot decompress record filesystem')
                if record.header.items_cd and not record.decompress_customdata():
                    raise ValueError('cannot decompress record custom data')

                record.header.data_format_version=DATA_FORMAT_VERSION
                record.header.history_stack.append((
                    IMPORT_CODE,
                    next_history_timestamp(record.header.history_stack),
                    imported_from,
                ))
                print_func(('progress','Compressing converted record'),True)
                output_created=True
                record.save(
                    print_func,
                    file_path=output_path,
                    progress_callback=lambda stage: print_func(
                        ('progress',stage),
                        True,
                    ),
                )
                output_created=True
    except Exception:
        if output_created and path_exists(output_path):
            remove(output_path)
        raise

class RecordImportCore(LibrerCore):
    def _cache_record_header(self,record,persist=True):
        return False

def import_foreign_records(
    command,source_paths,output_dir,label,compression_level,separate=False,
    abort_list=None,event_callback=None,
):
    emit=event_callback or print_func
    if isinstance(source_paths,(str,bytes)):
        source_paths=[source_paths]
    source_paths=list(source_paths)
    if not source_paths:
        raise ValueError('no source files to import')
    if not isdir(output_dir):
        raise NotADirectoryError(output_dir)
    for source_path in source_paths:
        if not path_exists(source_path):
            raise FileNotFoundError(source_path)
    if not 0<=compression_level<=ZSTD_MAX_COMPRESSION_LEVEL:
        raise ValueError(f'compression must be between 0 and {ZSTD_MAX_COMPRESSION_LEVEL}')

    core=RecordImportCore(output_dir,[],logging.getLogger('record-import'))
    imported_records=[]
    abort_list=abort_list if abort_list is not None else [False,False]

    def on_imported(record):
        imported_records.append(record)
        emit(('import','record',abspath(record.file_path)),True)

    def check_abort():
        return bool(abort_list and abort_list[0])

    parse_progress_time=[0]

    def report_parse_progress(file_index,source_path,current,total):
        now=perf_counter()
        if current not in (0,total) and now-parse_progress_time[0]<0.1:
            return
        parse_progress_time[0]=now
        emit(
            (
                'parse-progress',
                file_index,
                len(source_paths),
                basename(source_path),
                int(current),
                int(total),
            ),
            current==0 or current>=total,
        )

    def parse_source_files(parser):
        parsed=[]
        for file_index,source_path in enumerate(source_paths,1):
            def progress_callback(current,total,index=file_index,path=source_path):
                report_parse_progress(index,path,current,total)

            parsed.append((source_path,parser(source_path,progress_callback)))
        return parsed

    emit(('stage',0),True)
    emit(('info',f'Parsing {command} input files ...'),True)

    if command=='import-vvv':
        parsed=parse_source_files(core.parse_vvv_file)
        expected_records=(
            sum(len(volumes) for _source_path,volumes in parsed)
            if separate else 1
        )
        emit(('records-total',expected_records),True)
        if not any(volumes for _source_path,volumes in parsed):
            raise ValueError('VVV files contain no importable volumes')
        emit(('stage',1),True)
        if separate:
            for source_path,volumes in parsed:
                if check_abort():
                    break
                info=f'Imported from VVV CSV: {abspath(source_path)}'
                for postfix,volume_name in enumerate(sorted(volumes)):
                    if check_abort():
                        break
                    result=core.import_records_vvv(
                        compression_level,
                        postfix,
                        source_path,
                        volume_name,
                        volumes[volume_name],
                        info,
                        on_imported,
                        None,
                        cancel_check=check_abort,
                        print_func=emit,
                    )
                    if result:
                        raise ValueError(result)
        else:
            volume_rows=[]
            for _source_path,volumes in parsed:
                for volume_name in sorted(volumes):
                    for row in volumes[volume_name]:
                        volume_rows.append((volume_name,row))
            info='Imported from VVV CSV: ' + ', '.join(abspath(source_path) for source_path in source_paths)
            result=core.import_records_vvv_multi(
                compression_level,
                label or 'vvv-imported',
                volume_rows,
                info,
                on_imported,
                cancel_check=check_abort,
                print_func=emit,
            )
            if result:
                raise ValueError(result)

    elif command=='import-cathy':
        parsed=parse_source_files(core.parse_cathy_file)
        emit(('records-total',len(parsed) if separate else 1),True)
        emit(('stage',1),True)
        if separate:
            for source_path,cathy_data in parsed:
                if check_abort():
                    break
                (
                    version,created,device,volume,alias,serial_number,comment,
                    free_size,archive,cathy_entries,
                )=cathy_data
                filenames={
                    name
                    for entries in cathy_entries.values()
                    for _date,_size,name in entries
                }
                if not filenames:
                    raise ValueError('Cathy file contains no importable entries')
                record_label=label or splitext(basename(source_path))[0]
                created_text=strftime('%Y/%m/%d %H:%M:%S',localtime_catched(created))
                info=(
                    f'Imported from "Cathy" database: {abspath(source_path)}\n'
                    f'----------------+------------------------------------------------------------------------------------------------\n'
                    f'  version       : {version}\n'
                    f'  creation time : {created_text}\n'
                    f'  device        : {device}\n'
                    f'  volume        : {volume}\n'
                    f'  alias         : {alias}\n'
                    f'  serial number : {serial_number}\n'
                    f'  comment       : {comment}\n'
                    f'  free size     : {free_size}\n'
                    f'  archive       : {archive}\n'
                    f'----------------+------------------------------------------------------------------------------------------------'
                )
                result=core.import_records_caf_do(
                    compression_level,
                    '000',
                    record_label,
                    cathy_entries,
                    on_imported,
                    filenames,
                    info,
                    cancel_check=check_abort,
                    print_func=emit,
                )
                if result:
                    raise ValueError(result)
        else:
            caf_names_dict_dict={}
            filenames_set=set()
            info_rows=[["Volume","Alias","Date","Device","Ser.Num.","Comment"]]
            for index,(source_path,cathy_data) in enumerate(parsed):
                (
                    version,created,device,volume,alias,serial_number,comment,
                    free_size,archive,cathy_entries,
                )=cathy_data
                filenames_set.update(
                    name for entries in cathy_entries.values() for _date,_size,name in entries
                )
                folder_name=volume or splitext(basename(source_path))[0]
                if folder_name in caf_names_dict_dict:
                    folder_name=f'{folder_name} ({index+1})'
                caf_names_dict_dict[folder_name]=cathy_data
                info_rows.append([
                    volume,alias,strftime('%Y/%m/%d %H:%M:%S',localtime_catched(created)),
                    device,serial_number,comment,
                ])
            if not filenames_set:
                raise ValueError('Cathy files contain no importable entries')
            info_lines=get_nice_table(info_rows)
            info=(
                '================ Multiple Cathy database import ================\n'
                + '\n'.join(info_lines)
            )
            result=core.import_records_caf_do_multi(
                compression_level,
                label or 'cathy-imported',
                caf_names_dict_dict,
                on_imported,
                filenames_set,
                info,
                cancel_check=check_abort,
                print_func=emit,
            )
            if result:
                raise ValueError(result)

    elif command=='import-wii':
        parsed=core.get_wii_files_dict(source_paths,progress_callback=report_parse_progress)
        if not isinstance(parsed,tuple) or len(parsed)!=8:
            error=parsed[1] if isinstance(parsed,(tuple,list)) and len(parsed)>1 else parsed
            raise ValueError(f'Where Is It? parse failed: {error}')
        (
            filenames,filenames_per_disk,paths,paths_per_disk,
            paths_dict,paths_dict_per_disk,custom_data,custom_data_per_disk,
        )=parsed
        if not paths:
            raise ValueError('Where Is It? files contain no importable entries')
        emit(('records-total',len(paths_per_disk) if separate else 1),True)
        emit(('stage',1),True)
        if separate:
            for disk_name,paths_curr in paths_per_disk.items():
                if check_abort():
                    break
                file_count=0
                folder_count=0
                for size,is_dir,is_file,_symlink,_binding,_has_files,_mtime,_cd in paths_curr.values():
                    if is_dir:
                        folder_count+=1
                    elif is_file:
                        file_count+=1
                result=core.import_records_wii_do(
                    compression_level,
                    '000',
                    disk_name,
                    file_count,
                    folder_count,
                    filenames_per_disk[disk_name],
                    paths_curr,
                    paths_dict_per_disk[disk_name],
                    custom_data_per_disk[disk_name],
                    on_imported,
                    cancel_check=check_abort,
                    print_func=emit,
                )
                if result:
                    raise ValueError(result)
        else:
            file_count=0
            folder_count=0
            for size,is_dir,is_file,_symlink,_binding,_has_files,_mtime,_cd in paths.values():
                if is_dir:
                    folder_count+=1
                elif is_file:
                    file_count+=1
            result=core.import_records_wii_do(
                compression_level,
                0,
                label or 'WII-imported',
                file_count,
                folder_count,
                filenames,
                paths,
                paths_dict,
                custom_data,
                on_imported,
                cancel_check=check_abort,
                print_func=emit,
            )
            if result:
                raise ValueError(result)
    else:
        raise ValueError(f'unsupported foreign import command: {command}')

    if not imported_records and check_abort():
        return []
    if not imported_records:
        raise RuntimeError('import completed without creating a record')
    return [record.file_path for record in imported_records]

def get_nice_table(rows,sep='   '):
    rows=[[str(cell) for cell in row] for row in rows]
    if not rows:
        return []
    widths=[max(len(row[index]) for row in rows) for index in range(len(rows[0]))]
    return [sep.join(cell.ljust(widths[index]) for index,cell in enumerate(row)) for row in rows]

def import_foreign_records_from_config(config,event_callback=None):
    command=config.get('command','')
    if command not in ('import-vvv','import-cathy','import-wii'):
        raise ValueError(f'unsupported foreign import command: {command}')
    files=config.get('files') or []
    if isinstance(files,(str,bytes)):
        files=[files]
    output_dir=config.get('output_dir') or '.'
    label=config.get('label') or ''
    compression=int(config.get('compression',9))
    separate=bool(config.get('separate',False))
    return import_foreign_records(
        command,files,output_dir,label,compression,
        separate=separate,abort_list=abort_list,event_callback=event_callback,
    )

def run_import_job(config):
    operation=config.get('operation')
    if operation is None:
        operation='foreign' if config.get('command') in (
            'import-vvv','import-cathy','import-wii',
        ) else config.get('command')
    if operation not in ('foreign','records'):
        raise ValueError(f'unsupported import operation: {operation}')

    files=config.get('files') or []
    if isinstance(files,(str,bytes)):
        files=[files]
    if not files:
        raise ValueError('no source files to import')
    output_dir=config.get('output_dir') or '.'
    compression=int(config.get('compression',9))
    if not 0<=compression<=ZSTD_MAX_COMPRESSION_LEVEL:
        raise ValueError(
            f'compression must be between 0 and {ZSTD_MAX_COMPRESSION_LEVEL}'
        )

    record_paths=[]
    record_paths_set=set()
    errors=[]
    current_stage=[0]

    def publish(event,always=False):
        print_func({'protocol':1,**event},always)

    def add_record_path(path):
        if not isinstance(path,str) or not path:
            raise ValueError(f'invalid imported record path: {path!r}')
        path=abspath(path)
        if path not in record_paths_set:
            record_paths_set.add(path)
            record_paths.append(path)
            publish({'type':'record','path':path},True)

    def relay_legacy_event(data,always=False):
        if isinstance(data,dict):
            event=dict(data)
            event.pop('protocol',None)
            if event.get('type')=='record':
                add_record_path(event.get('path'))
            else:
                if event.get('type')=='error':
                    message=event.get('message')
                    if not isinstance(message,str) or not message:
                        raise ValueError(f'invalid import error event: {event!r}')
                    if message not in errors:
                        errors.append(message)
                publish(event,always)
            return
        if not isinstance(data,(tuple,list)) or not data:
            publish({'type':'progress','stage':'import','message':str(data)},always)
            return

        kind=data[0]
        if kind=='stage' and len(data)>1 and isinstance(data[1],int):
            current_stage[0]=data[1]
            publish({'type':'stage','stage':data[1]},always)
        elif kind=='info' and len(data)>1:
            publish({
                'type':'progress',
                'stage':'parsing' if current_stage[0]==0 else 'import',
                'message':str(data[1]),
            },always)
        elif kind=='parse-progress' and len(data)>=6:
            publish({
                'type':'progress',
                'stage':'parsing',
                'file_index':data[1],
                'file_count':data[2],
                'file':data[3],
                'current':data[4],
                'total':data[5],
            },always)
        elif kind=='records-total' and len(data)>1:
            publish({'type':'records-total','total':data[1]},True)
        elif kind=='compression' and len(data)>=3:
            phase=data[1]
            component=data[2]
            event={
                'type':'compression',
                'phase':phase,
                'component':component,
            }
            if phase=='start' and len(data)>=5:
                event.update(total_bytes=data[3],current_bytes=data[4])
            elif phase=='progress' and len(data)>=5:
                event.update(current_bytes=data[3],percent=data[4])
            publish(event,always)
        elif kind=='import' and len(data)>1:
            if data[1]=='record' and len(data)>2:
                add_record_path(data[2])
            elif data[1]=='finished' and len(data)>2:
                for path in data[2] if isinstance(data[2],list) else (data[2],):
                    add_record_path(path)
        elif kind=='error' and len(data)>1:
            message=str(data[1])
            if message not in errors:
                errors.append(message)
            publish({'type':'error','message':message},True)
        elif kind=='progress' and len(data)>1:
            publish({
                'type':'progress',
                'stage':'import',
                'message':str(data[1]),
            },always)
        else:
            publish({
                'type':'progress',
                'stage':'import',
                'message':' '.join(str(part) for part in data),
            },always)

    def report_progress(current,total,file_name,message):
        stage='compression' if message.startswith(('Serializing ','Compressing ')) else 'import'
        publish({
            'type':'progress',
            'stage':stage,
            'current':current,
            'total':total,
            'file':file_name,
            'message':message,
        })

    try:
        if operation=='foreign':
            imported_paths=import_foreign_records_from_config(
                config,event_callback=relay_legacy_event,
            )
            for path in imported_paths:
                add_record_path(path)
        else:
            if not isdir(output_dir):
                raise NotADirectoryError(output_dir)
            publish({'type':'records-total','total':len(files)},True)
            group=config.get('group')
            if group is not None and not isinstance(group,str):
                raise ValueError('group must be a string or null')
            core=RecordImportCore(output_dir,[],logging.getLogger('record-import'))
            core.read_records_pre()
            import_error=core.import_records(
                files,
                lambda record:add_record_path(record.file_path),
                group,
                report_progress,
                compression_level=compression,
                cancel_check=lambda:bool(abort_list[0]),
            )
            if import_error:
                message=str(import_error)
                errors.append(message)
                publish({'type':'error','message':message},True)
    except Exception as error:
        message=str(error)
        errors.append(message)
        publish({'type':'error','message':message},True)

    aborted=bool(abort_list[0])
    if not record_paths and not errors and not aborted:
        message='import completed without creating a record'
        errors.append(message)
        publish({'type':'error','message':message},True)
    publish({
        'type':'done',
        'paths':record_paths,
        'success':not errors and not aborted,
        'aborted':aborted,
    },True)
    return 2 if errors else 0

if __name__ == "__main__":
    VER_TIMESTAMP = get_ver_timestamp()

    args=parse_args(VER_TIMESTAMP)
    comm_dir=args.comm_dir

    gc_disable()

    signal_file=path_join(comm_dir,SIGNAL_FILE) if comm_dir else None
    caretaker_thread = Thread(target=lambda : caretaker(signal_file),daemon=False)
    caretaker_thread.start()

    print_info(args)

    if args.command == 'decode':
        output_path=args.output or f'{args.file}.json'
        if abspath(args.file)==abspath(output_path):
            print_info('output path must be different from input record')
            proper_exit(2)
        try:
            print_func(('stage',0),True)
            export_human_readable_record(args.file,output_path)
        except Exception as error:
            print_info(f'decode conversion error:{error}')
            proper_exit(2)
        print_func(('decode','finished',abspath(output_path)),True)

    elif args.command == 'import':
        try:
            if abspath(args.file)==abspath(args.output):
                raise ValueError('output path must be different from input record')
            print_func(('stage',0),True)
            import_librer_record(args.file,args.output)
        except Exception as error:
            print_info(f'import error:{error}')
            proper_exit(2)
        print_func(('import','finished',abspath(args.output)),True)

    elif args.command in ('import-vvv','import-cathy','import-wii'):
        try:
            imported_paths=import_foreign_records(
                args.command,
                args.file,
                abspath(args.output_dir),
                getattr(args,'label',None),
                args.compression,
                separate=(args.command=='import-vvv'),
                abort_list=abort_list,
            )
        except Exception as error:
            print_info(f'{args.command} error:{error}')
            proper_exit(2)
        print_func(('import','finished',[abspath(path) for path in imported_paths]),True)

    elif args.command in ('import-job','import-foreign'):
        try:
            with open(path_join(comm_dir,IMPORT_JSON_FILE),'r') as f:
                import_config=json_load(f)
            import_logger=logging.getLogger('record-import')
            import_logger.addHandler(logging.NullHandler())
            import_logger.propagate=False
            exit_code=run_import_job(import_config)
        except Exception as error:
            message=f'import job error:{error}'
            print_func({
                'protocol':1,
                'type':'error',
                'message':message,
            },True)
            print_func({
                'protocol':1,
                'type':'done',
                'paths':[],
                'success':False,
                'aborted':bool(abort_list[0]),
            },True)
            exit_code=2
        proper_exit(exit_code)

    elif args.command == 'search-batch':
        proper_exit(run_search_batch(comm_dir))

    elif args.command == 'search':
        #####################################################################
        record = LibrerRecord()
        load_result=record.load(args.file)
        if load_result:
            print_info(f'load error:{load_result}')
            proper_exit(3)

        print_info(f'record label:{record.header.label}')
        print_info(f'{comm_dir=}')
        if comm_dir:
            try:
                #with open(sep.join([comm_dir,SEARCH_DAT_FILE]),"rb") as f:
                with open(sep.join([comm_dir,SEARCH_DAT_FILE]),"r") as f:
                    search_dict = json_load(f)
                    print_info(f'{search_dict=}')
            except Exception as e:
                print_info(f'search error:{e}')
                proper_exit(2)

            (size_min,size_max,t_min,t_max,search_filename_search_kind,name_expr,name_case_sens,search_cd_search_kind,cd_expr,cd_case_sens,filename_fuzzy_threshold_str,cd_fuzzy_threshold_str,type_folders,type_files) = search_dict.values()

            try:
                filename_fuzzy_threshold = float(filename_fuzzy_threshold_str)
            except Exception as ce:
                filename_fuzzy_threshold = 0.0

            try:
                cd_fuzzy_threshold = float(cd_fuzzy_threshold_str)
            except Exception as ce:
                cd_fuzzy_threshold = 0.0

            name_regexp=bool(search_filename_search_kind == 'regexp')
            name_glob=bool(search_filename_search_kind == 'glob')
            name_fuzzy=bool(search_filename_search_kind == 'fuzzy')
            file_error=bool(search_filename_search_kind == 'error')

            if name_regexp:
                if res := test_regexp(name_expr):
                    proper_exit(res)

                re_obj_name=re_compile(name_expr)
                name_func_to_call = lambda x : re_obj_name.match(x)
                name_search_kind='regexp'
            elif name_glob:
                if name_case_sens:
                    re_obj_name=re_compile(translate(name_expr))
                    name_func_to_call = lambda x : re_obj_name.match(x)
                else:
                    re_obj_name=re_compile(translate(name_expr), IGNORECASE)
                    name_func_to_call = lambda x : re_obj_name.match(x)
                name_search_kind='glob'
            elif name_fuzzy:
                name_func_to_call = lambda x : bool(SequenceMatcher(None, name_expr, x).ratio()>filename_fuzzy_threshold)
                name_search_kind='fuzzy'
            elif file_error:
                name_func_to_call = None
                name_search_kind='error'

            else:
                name_func_to_call = None
                name_search_kind='dont'

            custom_data_needed=False

            cd_regexp=bool(search_cd_search_kind=='regexp')
            cd_glob=bool(search_cd_search_kind=='glob')
            cd_fuzzy=bool(search_cd_search_kind=='fuzzy')
            cd_error=bool(search_cd_search_kind=='error')
            cd_empty=bool(search_cd_search_kind=='empty')
            cd_aborted=bool(search_cd_search_kind=='aborted')
            cd_without=bool(search_cd_search_kind=='without')
            cd_ok=bool(search_cd_search_kind=='any')

            if cd_regexp:
                custom_data_needed=True
                if res := test_regexp(cd_expr):
                    proper_exit(res)
                re_obj_cd=re_compile(cd_expr, MULTILINE | DOTALL)
                cd_func_to_call = lambda x : re_obj_cd.match(x)

            elif cd_glob:
                custom_data_needed=True
                if cd_case_sens:
                    re_obj_cd=re_compile(translate(cd_expr), MULTILINE | DOTALL)
                    cd_func_to_call = lambda x : re_obj_cd.match(x)
                else:
                    re_obj_cd=re_compile(translate(cd_expr), MULTILINE | DOTALL | IGNORECASE)
                    cd_func_to_call = lambda x : re_obj_cd.match(x)
            elif cd_fuzzy:
                custom_data_needed=True
                cd_func_to_call = lambda x : bool(SequenceMatcher(None,cd_expr, x).ratio()>cd_fuzzy_threshold)
            elif cd_without:
                cd_func_to_call = None
            elif cd_empty:
                cd_func_to_call = None
            elif cd_error:
                cd_func_to_call = None
            elif cd_ok:
                cd_func_to_call = None
            else:
                #cd_search_kind='dont'
                cd_func_to_call = None

            #####################################################################
            t0 = perf_counter()
            record.decompress_filestructure()

            if custom_data_needed:
                record.decompress_customdata()

            print_info('search start')
            t1 = perf_counter()

            print_info(f'args:{args}')

            try:
                record.search_items(print_func_always,
                        size_min,size_max,
                        t_min,t_max,
                        name_search_kind,name_func_to_call,
                        search_cd_search_kind,cd_func_to_call,
                        type_folders,type_files,
                        print_info)
            except Exception as fe:
                print_info(f'search_items error:{fe}')

            t2 = perf_counter()
            print_info(f'finished. times:{t1-t0},{t2-t1}')
            ###################################################################

    elif args.command == 'create':
        if comm_dir:
            try:
                #try:
                file=sep.join([comm_dir,SCAN_JSON_FILE])
                with open(file,"r") as f:
                    create_dict = json_load(f)
                    #print_info(f'{create_dict=}',type(create_dict))
                    label,path_to_scan,check_dev,compression_level,max_subprocesses,cde_list,include_hidden,exclude = [ create_dict.get(key,default) for key,default in (("label","defaultlabel"),("path","."),("dev",True),("compression",9),("max_subprocesses",create_dict.get("threads",1)),("cde",()),("hidden",False),("exclude",())) ]
            except Exception as e:
                print_info(f'create error:{e}')
                proper_exit(2)
            else:
                new_record = LibrerRecord(label=label,scan_path=path_to_scan)

                try:
                    print_func(('stage',0),True)
                    new_record.scan(print_func,abort_list,tuple(cde_list),check_dev,include_hidden,exclude)
                    # pack_data() builds the indexed fs_* structures directly.
                    #print("new_record.filestructure",new_record.filestructure)

                except Exception as fe:
                    print_info(f'scan error:{fe}')
                else:
                    if not abort_list[0]:
                        if cde_list :
                            try:
                                print_func(('stage',1),True)
                                new_record.extract_customdata(print_func,abort_list,max_subprocesses=max_subprocesses)
                            except Exception as cde:
                                print_info(f'cde error:{cde}')

                        print_func(('stage',2),True)
                        try:
                            new_record.pack_data(print_func,cancel_check=lambda:abort_list[0])
                        except PackCancelledError:
                            print_func(('info','Packing cancelled'),True)
                            proper_exit(3)
                        # Required only when reading legacy records; new scans
                        # already have the indexed representation from pack_data().
                        #new_record.filestructure_old2new(new_record.filestructure,new_record.filenames)
                        new_record.parents2children_conv()
                        print_func(('stage',3),True)
                        try:
                            new_record.save(
                                print_func,
                                file_path=args.file,
                                compression_level=compression_level,
                                cancel_check=lambda:abort_list[0],
                            )
                        except CompressionCancelledError:
                            print_func(('info','Compression cancelled'),True)
                            proper_exit(3)
                        except Exception as save_error:
                            print_func(('error',f'record compression failed: {save_error}'),True)
                            proper_exit(2)
                        print_func(('stage',5),True)

        #####################################################################
    else:
        print_info(f'parse problem. command:{args.command}')
        proper_exit(1)

    proper_exit(0)
