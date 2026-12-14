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

from json import loads as json_loads
from re import search as re_search
from subprocess import run as subprocess_run
from pathlib import Path as pathlib_Path
from os import cpu_count,scandir,stat,sep,name as os_name,remove as os_remove,rename
from os.path import abspath,basename,dirname,join as path_join
from stat import FILE_ATTRIBUTE_HIDDEN as stat_FILE_ATTRIBUTE_HIDDEN
import sys
from time import sleep, perf_counter,time,strftime,localtime,mktime

VERSION_FILE = 'version.txt'

windows = bool(os_name=='nt')

def is_hidden_win(filepath):
    try:
        # DirEntry.stat() avoids converting the entry back to a path and keeps
        # one inaccessible item from aborting the scan of its whole folder.
        file_stat = filepath.stat(follow_symlinks=False) if hasattr(filepath, 'stat') else stat(filepath)
        return bool(file_stat.st_file_attributes & stat_FILE_ATTRIBUTE_HIDDEN)
    except (OSError, AttributeError):
        return False

def is_hidden_lin(filepath):
    return basename(abspath(filepath)).startswith('.')

is_hidden = is_hidden_win if windows else is_hidden_lin

if windows:
    from subprocess import CREATE_NO_WINDOW,DETACHED_PROCESS,CREATE_NEW_PROCESS_GROUP
else:
    from os import getpgid, killpg

is_frozen = bool(getattr(sys, 'frozen', False) or "__compiled__" in globals())

def get_dev_labes_dict():
    lsblk = subprocess_run(['lsblk','-fJ'],capture_output = True,text = True)
    lsblk.dict = json_loads(lsblk.stdout)

    res_map = {}
    def dict_parse(src_dict,res_map):
        if 'children' in src_dict:
            for l_elem in src_dict['children']:
                d_l_elem = dict(l_elem)
                dict_parse(d_l_elem,res_map)

        for mountpoint in src_dict['mountpoints']:
            res_map[mountpoint] = src_dict['label']

    for l_elem in lsblk.dict['blockdevices']:
        d_l_elem = dict(l_elem)
        dict_parse(d_l_elem,res_map)

    return res_map

def localtime_catched(t):
    try:
        #mtime sometimes happens to be negative (Virtual box ?)
        return localtime(t)
    except:
        return localtime(0)

def get_ver_timestamp():
    try:
        module_dir = dirname(__file__)
        version_paths = (
            pathlib_Path(path_join(module_dir, VERSION_FILE)),
            pathlib_Path(path_join(dirname(module_dir), VERSION_FILE)),
        )
        for version_path in version_paths:
            if version_path.is_file():
                return version_path.read_text(encoding='ASCII').strip()
        return ''
    except Exception as e_ver:
        print(e_ver)
        return ''

def bytes_to_str(num):
    if num < 1024:
        return "%s B" % num

    numx100=num*100

    for unit in ('kB','MB','GB','TB'):
        numx100 //= 1024
        if numx100 < 102400:
            s=str(numx100)
            s_main,s_frac=s[:-2],s[-2:]

            if s_frac_strip := s_frac.rstrip('0'):
                return "%s.%s %s" % (s_main,s_frac_strip,unit)

            return "%s %s" % (s_main,unit)

    return "BIG"

def fnumber(num):
    return str(format(num,',d').replace(',',' '))

def str_to_bytes(string):
    try:
        string = string.replace(' ','').lower().rstrip('b')
        string_endswith = string.endswith
        for suffix,weight in ( ('k',1024),('m',1024*1024),('g',1024*1024*1024),('t',1024*1024*1024*1024) ):
            if string_endswith(suffix):
                return int(string[0:-1]) * weight #no decimal point

        return int(string)
    except:
        return -1

def bools_to_byte(bool_values):
    byte = 0

    for value in bool_values:
        byte <<= 1
        if value:
            byte |= 1

    return byte

def byte_to_bools(byte, num_bools=10):
    bool_list = [False]*num_bools

    for i in range(num_bools):
        if byte & (1 << i):
            bool_list[num_bools-1-i]=True

    return tuple(bool_list)

def test_regexp(expr):
    teststring='abc'
    try:
        re_search(expr,teststring)
    except Exception as e:
        return e

    return None
