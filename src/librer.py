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

from os import sep,system,getcwd,name as os_name,cpu_count,environ,replace as os_replace,remove as os_remove
from os.path import abspath,normpath,basename,splitext as path_splitext,dirname,join as path_join,isfile as path_isfile,exists as path_exists,isdir
from gc import disable as gc_disable, enable as gc_enable,collect as gc_collect,set_threshold as gc_set_threshold, get_threshold as gc_get_threshold

from pathlib import Path
from tempfile import NamedTemporaryFile
from json import loads as json_loads
from pickle import loads as pickle_loads
from importlib.metadata import PackageNotFoundError, version as distribution_version
from time import strftime,time,mktime,perf_counter
from signal import signal,SIGINT

from tkinter import Tk,Toplevel,PhotoImage,Menu,Menubutton as TkMenubutton,Label,LabelFrame,Frame,StringVar,BooleanVar,IntVar,TclVersion, TkVersion
from tkinter import font as tk_font
from tkinter.ttk import Treeview,Checkbutton,Radiobutton,Scrollbar,Button,Menubutton,Entry,Scale,Style,Combobox,Separator
from tkinter.filedialog import askdirectory,asksaveasfilename,askopenfilename,askopenfilenames

def fixed_width_font(widget):
    preferred_font=preferred_fixed_width_font()
    try:
        available_fonts={family.casefold():family for family in tk_font.families(root=widget)}
    except Exception:
        available_fonts={}

    if preferred_font.casefold() in available_fonts:
        return available_fonts[preferred_font.casefold()]

    try:
        fallback_font=tk_font.nametofont('TkFixedFont',root=widget).actual('family')
        if fallback_font:
            return fallback_font
    except Exception:
        pass

    try:
        return tk_font.nametofont('TkDefaultFont',root=widget).actual('family')
    except Exception:
        return 'TkDefaultFont'

ABOUT_LICENSE_FONT_ENV='LIBRER_ABOUT_LICENSE_FONT'

def about_license_font(widget=None):
    requested_font=environ.get(ABOUT_LICENSE_FONT_ENV,'').strip()
    fallback_font='Berlin Sans FB' if os_name=='nt' else 'Courier'
    candidates=[]
    if requested_font:
        candidates.append(requested_font)
    candidates.append(fallback_font)
    if fallback_font.casefold()!='courier':
        candidates.append('Courier')

    available_fonts=None
    try:
        available_fonts={
            family.casefold():family
            for family in tk_font.families(root=widget)
        }
    except Exception:
        pass

    if available_fonts is None:
        return fallback_font

    for candidate in candidates:
        available_font=available_fonts.get(candidate.casefold())
        if available_font:
            return available_font

    return 'Courier'

def preferred_fixed_width_font():
    return 'Courier New' if os_name=='nt' else 'Courier'

if TkVersion<9.0:
    print('dnd active !')
    from tkinterdnd2 import DND_FILES, TkinterDnD
else:
    print('no dnd !')

from locale import getencoding
print('encoding =',getencoding())

from time import sleep
from threading import Thread
from traceback import format_stack
import sys
import logging
import re
from shutil import rmtree,which as shutil_which
from collections import defaultdict

#from pickle import dumps, loads
from json import dumps as json_dumps
from msgpack import packb, unpackb
from dateparser import parse as parse_datetime

from csv import reader as csv_reader
from zstandard import ZstdCompressor,ZstdDecompressor,train_dictionary
from psutil import disk_partitions
from librer_images import librer_image

from dialogs import *
from core import *
from text import LANGUAGES

from tempfile import mkdtemp
#from shlex import quote as shlex_quote

windows = bool(os_name=='nt')

langs=LANGUAGES()

STR=langs.STR

if windows:
    from os import startfile
    from win32api import GetVolumeInformation

l_info = logging.info
l_warning = logging.warning
l_error = logging.error

###########################################################################################################################################

CFG_THEME='theme'
CFG_EXCLUDE='exclude'

CFG_KEY_CDE_SETTINGS = 'cde_settings'
CFG_KEY_SINGLE_DEVICE = 'single_device'
CFG_KEY_DEFAULT_COMPRESSION_LEVEL = 'default_compression_level'
CFG_KEY_MAX_SUBPROCESSES = 'max_subprocesses'

CFG_KEY_search_size_min = 'search_size_min'
CFG_KEY_search_size_max = 'search_size_max'

CFG_KEY_search_modtime_min = 'search_modtime_min'
CFG_KEY_search_modtime_max = 'search_modtime_max'

CFG_KEY_search_range_all = 'search_range_all'
CFG_KEY_SEARCH_TYPE_FOLDERS = 'search_type_folders'
CFG_KEY_SEARCH_TYPE_FILES = 'search_type_files'
CFG_KEY_search_cd_search_kind = 'search_cd_search_kind'
CFG_KEY_search_filename_search_kind = 'search_filename_search_kind'

CFG_KEY_search_name_regexp = 'search_name_regexp'
CFG_KEY_search_name_glob = 'search_name_glob'
CFG_KEY_search_name_fuzz = 'search_name_fuzz'
CFG_KEY_search_name_case_sens = 'search_name_case_sens'

CFG_KEY_search_cd_regexp = 'search_cd_regexp'
CFG_KEY_search_cd_glob = 'search_cd_glob'
CFG_KEY_search_cd_fuzz = 'search_cd_fuzz'
CFG_KEY_search_cd_case_sens = 'search_cd_case_sens'

CFG_KEY_SEARCH_FILENAME_FUZZY_THRESHOLD = 'search_filename_fuzzy_threshold'
CFG_KEY_SEARCH_CD_FUZZY_THRESHOLD = 'search_cd_fuzzy_threshold'

CFG_KEY_SEARCH_TXT_STRING = 'search_txt_string'
CFG_KEY_SEARCH_TXT_CS = 'search_txt_cs'

CFG_LANG = 'lang'

CFG_last_dir = 'last_dir'
CFG_geometry = 'geometry'
CFG_geometry_search = 'geometry_search'
CFG_DIALOG_GEOMETRIES = 'dialog_geometries'
CFG_KEY_SHOW_SEARCH_DIALOG = 'show_search_dialog'
CFG_KEY_SHOW_SEARCH_RESULTS_DIALOG = 'show_search_results_dialog'
CFG_KEY_SHOW_CUSTOM_DATA_DIALOG = 'show_custom_data_dialog'
CFG_SORTING = 'sorting'
CFG_SORTING_RESULTS = 'sorting_results'
CFG_KEY_SHOW_TOOLTIPS_INFO = 'show_tooltips_info'
CFG_KEY_SHOW_TOOLTIPS_HELP = 'show_tooltips_help'
CFG_KEY_groups_collapse = 'groups_collapse'
CFG_KEY_include_hidden = 'include_hidden'
CFG_KEY_check_duplicate_path = 'check_duplicate_path'
CFG_KEY_column_time = 'column_time'
CFG_KEY_column_size = 'column_size'
CFG_KEY_column_free = 'column_free'
CFG_KEY_column_record_size = 'column_record_size'
CFG_KEY_column_scan_path = 'column_scan_path'
CFG_KEY_column_cd_size = 'column_cd_size'
CFG_KEY_column_cd_refs = 'column_cd_refs'
CFG_KEY_column_fs_items = 'column_fs_items'
CFG_KEY_SELECT_SEARCH_RESULT = 'select_search_result'
CFG_KEY_after_action = 'after_search'
CFG_KEY_expand_search_results = 'expand_search_results'
CFG_KEY_SEARCH_RESULTS_COLUMN_SIZE = 'search_results_column_size'
CFG_KEY_SEARCH_RESULTS_COLUMN_TIME = 'search_results_column_time'

cfg_defaults={
    CFG_THEME:'Vista' if windows else 'Clam',
    CFG_EXCLUDE:'pagefile.sys' if windows else 'lost+found:System Volume Information:$RECYCLE.BIN:.Trash-*',
    CFG_KEY_SINGLE_DEVICE:True,
    CFG_KEY_CDE_SETTINGS:[],
    CFG_KEY_DEFAULT_COMPRESSION_LEVEL:9,
    CFG_KEY_MAX_SUBPROCESSES:max(1,cpu_count() or 1),

    CFG_KEY_search_range_all:False,
    CFG_KEY_SEARCH_TYPE_FOLDERS:True,
    CFG_KEY_SEARCH_TYPE_FILES:True,
    CFG_KEY_search_filename_search_kind:'dont',
    CFG_KEY_search_cd_search_kind:'dont',

    CFG_KEY_search_size_min:'',
    CFG_KEY_search_size_max:'',

    CFG_KEY_search_modtime_min:'',
    CFG_KEY_search_modtime_max:'',

    CFG_KEY_search_name_regexp:'',
    CFG_KEY_search_name_glob:'',
    CFG_KEY_search_name_fuzz:'',
    CFG_KEY_search_name_case_sens:not windows,

    CFG_KEY_search_cd_regexp:'',
    CFG_KEY_search_cd_glob:'',
    CFG_KEY_search_cd_fuzz:'',
    CFG_KEY_search_cd_case_sens:False,

    CFG_KEY_SEARCH_FILENAME_FUZZY_THRESHOLD:'0.95',
    CFG_KEY_SEARCH_CD_FUZZY_THRESHOLD:'0.95',

    CFG_KEY_SEARCH_TXT_STRING:'',
    CFG_KEY_SEARCH_TXT_CS:False,
    CFG_LANG:'English',

    CFG_last_dir:'.',
    CFG_geometry:'',
    CFG_geometry_search:'',
    CFG_DIALOG_GEOMETRIES:{},
    CFG_KEY_SHOW_SEARCH_DIALOG:False,
    CFG_KEY_SHOW_SEARCH_RESULTS_DIALOG:False,
    CFG_KEY_SHOW_CUSTOM_DATA_DIALOG:False,
    CFG_KEY_SHOW_TOOLTIPS_HELP:True,
    CFG_KEY_SHOW_TOOLTIPS_INFO:True,
    CFG_KEY_groups_collapse:True,
    CFG_KEY_include_hidden:False,
    CFG_KEY_check_duplicate_path:True,
    CFG_KEY_column_time:False,
    CFG_KEY_column_size:False,
    CFG_KEY_column_free:False,
    CFG_KEY_column_record_size:False,
    CFG_KEY_column_scan_path:False,
    CFG_KEY_column_cd_size:False,
    CFG_KEY_column_cd_refs:False,
    CFG_KEY_column_fs_items:False,
    CFG_KEY_SELECT_SEARCH_RESULT:False,
    CFG_KEY_after_action:1,
    CFG_KEY_expand_search_results:True,
    CFG_KEY_SEARCH_RESULTS_COLUMN_SIZE:True,
    CFG_KEY_SEARCH_RESULTS_COLUMN_TIME:True,
}

HOMEPAGE='https://github.com/PJDude/librer'

def package_version(distribution_name,module_name,fallback='unknown'):
    try:
        return distribution_version(distribution_name)
    except PackageNotFoundError:
        module=sys.modules.get(module_name)
        return str(getattr(module,'__version__',fallback))

CONFIG_FILE='config.json'
LEGACY_CONFIG_FILE='cfg'

class Config:
    def __init__(self,config_dir):
        self.cfg = {}

        self.path = config_dir
        self.file = path_join(self.path,CONFIG_FILE)
        self.legacy_file = path_join(self.path,LEGACY_CONFIG_FILE)

    @staticmethod
    def _validate(data):
        if not isinstance(data,dict):
            raise ValueError('configuration must be a JSON object')
        if any(not isinstance(key,str) for key in data):
            raise ValueError('configuration keys must be strings')

        # Migrate persisted keys from versions that named this feature "find".
        legacy_search_keys={
            'find_size_min':'search_size_min',
            'find_size_max':'search_size_max',
            'find_modtime_min':'search_modtime_min',
            'find_modtime_max':'search_modtime_max',
            'find_range_all':'search_range_all',
            'find_type_folders':'search_type_folders',
            'find_type_files':'search_type_files',
            'find_cd_search_kind':'search_cd_search_kind',
            'find_filename_search_kind':'search_filename_search_kind',
            'find_name_regexp':'search_name_regexp',
            'find_name_glob':'search_name_glob',
            'find_name_fuzz':'search_name_fuzz',
            'name_case_sens':'search_name_case_sens',
            'find_cd_regexp':'search_cd_regexp',
            'find_cd_glob':'search_cd_glob',
            'find_cd_fuzz':'search_cd_fuzz',
            'cd_case_sens':'search_cd_case_sens',
            'filename_fuzzy_threshold':'search_filename_fuzzy_threshold',
            'cd_fuzzy_threshold':'search_cd_fuzzy_threshold',
            'select_found':'select_search_result',
            'show_find_dialog':'show_search_dialog',
        }
        for legacy_key,search_key in legacy_search_keys.items():
            if legacy_key in data:
                data.setdefault(search_key,data.pop(legacy_key))

        geometry_map=data.get(CFG_DIALOG_GEOMETRIES)
        if isinstance(geometry_map,dict):
            # Keep saved dialog sizes when renaming the search dialogs.
            legacy_geometry_keys={
                'progress_find':'progress_search',
                'info_find':'info_search',
                'text_find':'text_search',
                'results_find':'results_search',
            }
            if 'find' in geometry_map:
                legacy_geometry=geometry_map.pop('find')
                if 'search_dialog' not in geometry_map:
                    if isinstance(legacy_geometry,str):
                        saved_width,separator,dimensions=legacy_geometry.partition('x')
                        if separator and saved_width.isdecimal() and int(saved_width)<=800:
                            legacy_geometry=f'720x{dimensions}'
                    geometry_map['search_dialog']=legacy_geometry
            for legacy_key,search_key in legacy_geometry_keys.items():
                if legacy_key in geometry_map:
                    geometry_map.setdefault(search_key,geometry_map.pop(legacy_key))
        return data

    def write(self):
        l_info('writing config')
        temporary_path=None
        try:
            Path(self.path).mkdir(parents=True,exist_ok=True)
            config_data=self._validate(self.cfg)
            with NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                newline='\n',
                dir=self.path,
                prefix=f'.{CONFIG_FILE}.',
                suffix='.tmp',
                delete=False,
            ) as file:
                temporary_path=file.name
                file.write(json_dumps(config_data,ensure_ascii=False,indent=2,sort_keys=True))
                file.write('\n')
            os_replace(temporary_path,self.file)
            return None
        except Exception as e:
            if temporary_path:
                try:
                    os_remove(temporary_path)
                except OSError:
                    pass
            error_message=f'cannot write {CONFIG_FILE}: {e}'
            l_error(error_message)
            return error_message

    def read(self):
        l_info('reading config')
        has_config=path_isfile(self.file)
        has_legacy=path_isfile(self.legacy_file)

        if has_config:
            try:
                with open(self.file,'r',encoding='utf-8') as file:
                    self.cfg=self._validate(json_loads(file.read()))
                return
            except Exception as e:
                l_error('cannot read %s: %s',self.file,e)

        if has_legacy:
            try:
                with open(self.legacy_file,'rb') as file:
                    legacy_payload=ZstdDecompressor().decompress(file.read())
                try:
                    legacy_data=unpackb(legacy_payload)
                except Exception:
                    try:
                        legacy_data=pickle_loads(legacy_payload)
                    except Exception:
                        legacy_data=json_loads(legacy_payload.decode('utf-8'))
                self.cfg=self._validate(legacy_data)
            except Exception as e:
                l_error('cannot read legacy config %s: %s',self.legacy_file,e)
            else:
                migration_error=self.write()
                if migration_error is None:
                    try:
                        send2trash_delete(self.legacy_file)
                    except Exception as e:
                        l_error('cannot remove migrated config %s: %s',self.legacy_file,e)
                return

        if has_config or has_legacy:
            self.cfg={}
            return

        l_warning('no config file: %s',self.file)
        l_info('setting defaults')
        #use,mask,smin,smax,exe,pars,shell,timeout,crc

        if windows:
            line_list1  = ['0','*.7z,*.zip,*.bz2,*.xz,*.z,*.gzip,*.iso,*.rar,*.arj,*.lzh,*.lzma,*.vdi,*.vhd','','','C:\\Program Files\\7-Zip\\7z.exe','l %','0','10','0']
            line_list1a = ['0','*.rar','','','C:\\Program Files\\WinRAR\\UnRAR.exe','l %','0','10','0']
            line_list2 =  ['0','*.txt,*.nfo,*.url,*.sh,*.bat','1','256kB','more %','','1','5','0']
            line_list3 =  ['0','*.pls,*.m3u,*.cue,*.plp,*.m3u8,*.mpcpl,*.srt,*.sub,*.inf','','','more %','','1','5','0']
            line_list4 =  ['0','*.aac,*.ac3,*.aiff,*.dts,*.dtshd,*.flac,*.h261,*.h263,*.h264,*.iff,*.m4v,*.matroska,*.mpc,*.mp3,*.mp4,*.mpeg,*.mkv,*.ts,*.ogg,*.wav,*.wv,*.avi','','','ffprobe.exe','-hide_banner %','0','5','0']
            line_list4a = ['0','*.mp3,*.mp4,*.mpeg,*.mkv','','','MediaInfo.exe','%','0','5','0']
            line_list5 =  ['0','*.jpg','','','exiftool.exe','%','0','5','0']
            line_list5a = ['0','*.exe','','','exiftool.exe','%','0','5','0']
            line_list6 =  ['0','*.tar,*.tgz,*.tar.gz,*.tar.bz2,*.tbz,*.tar.xz','','','tar','tvf %','0','60','0']
            line_list7 =  ['0','*.pdf','','','pdftotext.exe','-f 0 -l 3 -layout % -','0','10','0']

            cde_sklejka_list=[line_list1,line_list1a,line_list2,line_list3,line_list4,line_list4a,line_list5,line_list5a,line_list6,line_list7]
        else:
            line_list1 =  ['0','*.7z,*.zip,*.bz2,*.xz,*.z,*.gzip,*.iso,*.rar,*.arj,*.lzh,*.lzma,*.vdi,*.vhd','','','7z','l %','0','10','0']
            line_list2 =  ['0','*.txt,*.nfo,*.url,*.sh,*.bat','1','256kB','cat','%','0','5','0']
            line_list3 =  ['0','*.pls,*.m3u,*.cue,*.plp,*.m3u8,*.mpcpl,*.srt,*.sub,*.inf','','','cat','%','0','5','0']
            line_list4 =  ['0','*.aac,*.ac3,*.aiff,*.dts,*.dtshd,*.flac,*.h261,*.h263,*.h264,*.iff,*.m4v,*.matroska,*.mpc,*.mp3,*.mp4,*.mpeg,*.mkv,*.ts,*.ogg,*.wav,*.wv,*.avi','','','ffprobe','-hide_banner %','0','5','0']
            line_list5 =  ['0','*.jpg','','','exif','%','0','5','0']
            line_list6 =  ['0','*.tar,*.tgz,*.tar.gz,*.tar.bz2,*.tbz,*.tar.xz','','','tar','tvf %','0','60','0']
            line_list7 =  ['0','*.pdf','','','pdftotext','-f 0 -l 3 -layout % -','0','10','0']

            cde_sklejka_list=[line_list1,line_list2,line_list3,line_list4,line_list5,line_list6,line_list7]
        self.set(CFG_KEY_CDE_SETTINGS,cde_sklejka_list)
        self.write()

    def set(self,key,val):
        self.cfg[key]=val
        return val

    def get(self,key):
        try:
            res=self.cfg[key]
        except Exception as e:
            l_warning('gettting config key: %s',key)
            l_warning(e)

            res=cfg_defaults[key]

            self.cfg[key]=res

        return res

###########################################################

# Make the running script available under its import name for mixin globals.
sys.modules.setdefault("librer", sys.modules[__name__])

from gui_dialogs import GuiDialogsMixin, bind_app_globals as _bind_dialog_globals
from gui_import_actions import GuiImportActionsMixin, bind_app_globals as _bind_import_globals
from gui_navigation import GuiNavigationMixin, bind_app_globals as _bind_navigation_globals
from gui_records import GuiRecordsMixin, bind_app_globals as _bind_record_globals

class Gui(GuiDialogsMixin, GuiImportActionsMixin, GuiNavigationMixin, GuiRecordsMixin):
    ################################################
    def processing_off(self,caller_id=None):
        #print('processing_off',self.block_processing_stack,caller_id)
        gc_disable()
        self.block_processing_stack.append(caller_id)

        disable = lambda menu : self.menubar_entryconfig(menu, state="disabled")

        _ = {disable(menu) for menu in ('File','Help') }
        self.toolbar_refresh()

        self.menubar_config(cursor='watch')
        self.main_config(cursor='watch')

    ################################################
    def processing_on(self):
        #print('processing_on',self.block_processing_stack)
        if not self.block_processing_stack:
            l_warning('processing_on called without a matching processing_off')
            return
        self.block_processing_stack.pop()

        if not self.block_processing_stack:
            norm = lambda menu : self.menubar_entryconfig(menu, state="normal")

            _ = {norm(menu) for menu in ('File','Help') }
            self.toolbar_refresh()

            self.main_config(cursor='')
            self.menubar_config(cursor='')
            gc_collect()
            gc_enable()

    key_press_processing=False

    def select_all(self,event):
        event.widget.select_range(0, 'end')
        event.widget.icursor('end')
        return 'break'  # Prevents default behavior

    def __init__(self,cwd):
        self.block_processing_stack=['init']
        gc_disable()

        self.type_info_or_help={}
        self.widget_tooltip_text={}
        self.widget_tooltip_types={}
        self.cfg = Config(DATA_DIR)
        self.cfg.read()
        self.cfg_get=self.cfg.get
        configured_language=self.cfg_get(CFG_LANG)
        if configured_language=='Português (Brasil)':
            configured_language='Português'
            self.cfg.set(CFG_LANG,configured_language)
        langs.set(configured_language)

        self.cwd=cwd

        self.last_dir = self.cfg_get(CFG_last_dir).replace('/',sep)

        signal(SIGINT, lambda a, k : self.handle_sigint())

        self.main_locked_by_child=None
        self.search_in_progress=False
        ####################################################################

        if TkVersion<9.0:
            try:
                self_main = self.main = TkinterDnD.Tk()
                self_main.drop_target_register(DND_FILES)
                self_main.dnd_bind('<<Drop>>', lambda e: self.main_drop(e.data) )
            except Exception as dnd_e:
                print("DND1 ERROR:",dnd_e)
        else:
            self_main = self.main = Tk()

        self.main.dialog_geometry_config=self.cfg
        self.main_config = self.main.config

        self_main.title(f'Librer {VER_TIMESTAMP}')
        self_main.protocol("WM_DELETE_WINDOW", self.delete_window_wrapper)
        self_main.withdraw()

        self.main_update = self_main.update
        self.main_update()

        self_main.minsize(800, 600)

        self_main.option_add('*Dialog.msg.font', (fixed_width_font(self_main),10))
        #self_main.option_add('*Dialog.msg.width', 220)
        #self_main.option_add("*Dialog.msg.wrapLength", "8i")

        if self_main.winfo_screenwidth()>=1600 and self_main.winfo_screenheight()>=1024:
            self_main.geometry('1200x800')
        elif self_main.winfo_screenwidth()>=1200 and self_main.winfo_screenheight()>=800:
            self_main.geometry('1024x768')

        self_ico = self.ico = { img:PhotoImage(data = img_data) for img,img_data in librer_image.items() }
        self.ico_save = self_ico.get('save', self_ico['record_export'])

        self.hg_index = 0
        hg_indices=('01','02','03','04','05','06','07','08', '11','12','13','14','15','16','17','18', '21','22','23','24','25','26','27','28', '31','32','33','34','35','36','37','38',)
        self.hg_ico={ i:self_ico[str('hg'+j)] for i,j in enumerate(hg_indices) }

        self.hg_ico_len = len(self.hg_ico)

        self.ico_record_new = self_ico['record_new']
        self.ico_record_delete = self_ico['record_delete']
        self.ico_record_raw = self_ico['record_raw']
        self.ico_record_pure = self_ico['record_pure']
        self.ico_record_import = self_ico['record_import']
        self.ico_record_export = self_ico['record_export']
        self.ico_record_raw_cd = self_ico['record_raw_cd']
        self.ico_record = self_ico['record']
        self.ico_records_all = self_ico['records_all']
        self.ico_record_cd = self_ico['record_cd']
        self.ico_record_cd_loaded = self_ico['record_cd_loaded']
        self.ico_cd_ok = self_ico['cd_ok']
        self.ico_cd_ok_crc = self_ico['cd_ok_crc']
        self.ico_cd_error = self_ico['cd_error']
        self.ico_cd_error_crc = self_ico['cd_error_crc']

        self.ico_cd_aborted = self_ico['cd_aborted']
        self.ico_cd_empty = self_ico['cd_empty']

        self.ico_crc = self_ico['crc']
        self.ico_license = self_ico['license']
        self.ico_timeout = self_ico['timeout']
        self.ico_smaller = self_ico['smaller']
        self.ico_bigger = self_ico['bigger']
        self.ico_test_col = self_ico['test_col']
        self.ico_shell = self_ico['shell']
        self.ico_search_text = self_ico['search_text']
        self.ico_left = self_ico['left']
        self.ico_right = self_ico['right']

        self.ico_search = self_ico['search']
        self.ico_start = self_ico['start']
        self.ico_stop = self_ico['stop']
        self.ico_abort = self_ico['abort']

        self.ico_folder = self_ico['folder']
        self.ico_folder_link = self_ico['folder_link']
        self.ico_folder_error = self_ico['folder_error']
        self.ico_warning = self_ico['warning']
        self.ico_empty = self_ico['empty']
        self.ico_cancel = self_ico['cancel']
        self.ico_open = self_ico['open']
        self.ico_drive = self_ico['drive']
        self.ico_up = self_ico['up']
        self.ico_info = self_ico['info']
        self.ico_group = self_ico['group']
        self.ico_group_new = self_ico['group_new']
        self.ico_group_remove = self_ico['group_delete']
        self.ico_group_assign = self_ico['group_assign']

        #self.ico_delete = self_ico['delete']

        self_ico_librer = self.ico_librer = self_ico['librer']
        self.ico_librer_small = self_ico['librer_small']
        self.ico_test = self_ico['test']
        self.main_icon_tuple = (self.ico_librer,self.ico_librer_small)

        self_main.iconphoto(True, *self.main_icon_tuple)

        self.RECORD_RAW='r'
        self.RECORD='R'
        self.DIR='D'
        self.DIRLINK='L'
        self.LINK='l'
        self.FILE='F'
        self.FILELINK='l'

        self.SYMLINK='S'

        self.FOUND = 'X'

        self.GROUP = 'z'

        #import tkinter.font as tkFont
        #default_font = tkFont.nametofont("TkDefaultFont")
        #default_font.configure(family="Monospace regular",size=9)
        #default_font.configure(size=8)

        #self.defaultFont = font.nametofont("TkDefaultFont")
        #self.defaultFont.configure(family="Monospace regular",size=8,weight=font.BOLD)
        #self.defaultFont.configure(family="Monospace regular",size=10)
        #self_main.option_add("*Font", self.defaultFont)

        self_tooltip = self.tooltip = Toplevel(self_main)
        self.tooltip_withdraw = self_tooltip.withdraw
        self.tooltip_withdraw()
        self.tooltip_deiconify = self_tooltip.deiconify
        self.tooltip_wm_geometry = self_tooltip.wm_geometry

        self.tooltip.wm_overrideredirect(True)
        self.tooltip_lab=Label(self_tooltip, justify='left', background="#ffffe0", relief='solid', borderwidth=0, wraplength = 1200)

        try:
            self.tooltip_lab.configure(font=(fixed_width_font(self_tooltip), 10))
        except:
            try:
                self.tooltip_lab.configure(font=('TkFixedFont', 10))
            except:
                pass

        self.tooltip_lab.pack(ipadx=1)
        self.tooltip_lab_configure = self.tooltip_lab.configure

        ####################################################################
        themes_names= ['Clam', 'Alt']
        if windows:
            themes_names = ['Vista','Winnative'] + themes_names

        #print('themes_names:',themes_names)
        self.themes_combos={}

        for name in themes_names:
            for darkness,darknesscode in (('',0),('Dark',1)):
                full_name = name + ((' ' + darkness) if darknesscode else '')
                self.themes_combos[full_name]=name.lower(),darknesscode

        self.default_theme='vista' if windows else 'clam'

        configured_theme=self.cfg_get(CFG_THEME)
        theme_name,black_theme=self.themes_combos.get(configured_theme,(self.default_theme,0))
        self.current_theme_label=configured_theme if configured_theme in self.themes_combos else next(
            label for label,(name,dark) in self.themes_combos.items()
            if name==self.default_theme and not dark
        )

        if black_theme:
            bg_focus='dark green'
            bg_sel='gray30'
            self.bg_content='black'
            self.fg_content='white'
            self.col_found='tomato'
            self.col_record='azure'
            self.col_record_raw='ghost white'
        else:
            bg_focus='pale green'
            bg_sel='#AAAAAA'
            self.bg_content='white'
            self.fg_content='black'
            self.col_found='red'
            self.col_record='green4'
            self.col_record_raw='gray'

        style = self.ttk_style = Style()

        try:
            self.active_ttk_theme=self.theme_variant_name(style,theme_name)
        except Exception as e:
            print("cannot set theme - setting default")
            print(e)

            self.cfg.set(CFG_THEME,self.default_theme)

            sys_exit(1)

        style.theme_use(self.active_ttk_theme)
        self.remove_treeview_layout_border()
        self.bg_color = self.theme_background_color(style)

        style_configure = style.configure
        style_map = style.map
        tree_heading_font=style.lookup('Treeview','font') or 'TkDefaultFont'

        style_configure("TButton",anchor="center",background=self.bg_color,foreground='black',font='TkDefaultFont',padding=(4,1),borderwidth=1)
        style_map("TButton",background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)],relief=[('disabled',"flat"),('',"raised")],foreground=[('disabled',"gray"),('!disabled','black')])
        style_configure("Icon.TButton",anchor="center",background=self.bg_color,foreground='black',font='TkDefaultFont',padding=2,borderwidth=1,relief='raised')
        style_map("Icon.TButton",background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)],relief=[('pressed','sunken'),('disabled','raised'),('',"raised")],foreground=[('disabled',"gray"),('!disabled','black')])
        style_configure("Toolbutton",background=self.bg_color,foreground='black',font='TkDefaultFont',padding=1)
        style_map("Toolbutton",background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)],foreground=[('disabled',"gray"),('!disabled','black')])

        style_configure("TCheckbutton",background=self.bg_color,foreground='black',font='TkDefaultFont',anchor='center',padding=(4,0,4,0))

        style_map("TCheckbutton",background=[('disabled',self.bg_color),('active',self.bg_color),('',self.bg_color)],indicatorbackground=[("disabled",self.bg_color),('','white')],indicatorforeground=[("disabled",'darkgray'),('','black')],relief=[('disabled',"flat"),('',"sunken")],foreground=[('disabled',"gray"),('!disabled','black')])

        style_configure('TRadiobutton', background=self.bg_color)
        style_configure('TMenubutton', background=self.bg_color,foreground='black')
        style_map('TMenubutton',background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)])
        style_map('TMenubutton',foreground=[('disabled','gray'),('!disabled','black')])

        style_map("TEntry", foreground=[("disabled",'darkgray'),('','black')],relief=[("disabled",'flat'),('','sunken')],borderwidth=[("disabled",0),('',2)],fieldbackground=[("disabled",self.bg_color),('','white')])

        style_map("Treeview.Heading", relief=[('','raised')] )

        self.rowhight=18
        style_configure("Treeview",rowheight=self.rowhight)
        style_configure("Treeview", fieldbackground=self.bg_content,background = self.bg_color,borderwidth=0,foreground=self.fg_content)

        style_configure("TScale", background=self.bg_color)
        style_configure('TScale.slider', background=self.bg_color)
        style_configure('TScale.Horizontal.TScale', background=self.bg_color)

        style_map('Treeview', background=[('focus',bg_focus),('selected',bg_sel),('',self.bg_content)] )

        style_configure("TCombobox",font='TkDefaultFont',padding=(3,1))

        style.element_create("Treeheading.border", "from", "default")
        style.layout("Treeview.Heading", [
            ("Treeheading.cell", {'sticky': 'nswe'}),
            ("Treeheading.border", {'sticky':'nswe', 'children': [
                ("Treeheading.padding", {'sticky':'nswe', 'children': [
                    ("Treeheading.image", {'side':'right', 'sticky':''}),
                    ("Treeheading.text", {'sticky':'we'})
                ]})
            ]}),
        ])

        style_configure("Treeview.Heading",background=self.bg_color,foreground="black",relief="groove",font=tree_heading_font,padding=(4,2))
        style_map("Treeview.Heading",relief=[('active','raised'),('pressed','sunken')])

        style_configure("Treeview",background=self.bg_color, relief="flat",borderwidth=0)

        #######################################################################
        # Use an in-window frame so menus and compact action buttons share one
        # row on both Windows and Linux (native Tk menubars are platform placed).
        menubar = self.menubar = Frame(self_main,bg=self.bg_color,bd=0,relief='flat')
        menubar.pack(side='top',fill='x')
        #######################################################################

        self.tooltip_message={}

        self.menubar_config = menubar.configure
        self.menubar_cget = menubar.cget
        self.menu_button_by_label={}

        def menubar_entryconfig(menu_label,**kwargs):
            self.menu_button_by_label[menu_label].configure(**kwargs)

        self.menubar_entryconfig = menubar_entryconfig
        self.menubar_norm = lambda x : self.menubar_entryconfig(x, state="normal")
        self.menubar_disable = lambda x : self.menubar_entryconfig(x, state="disabled")

        self.toolbar_buttons={}

        (status_frame := Frame(self_main,bg=self.bg_color)).pack(side='bottom', fill='both')

        self.status_records_all=Label(status_frame,image=self.ico_records_all,text='--',width=200,borderwidth=2,bg=self.bg_color,relief='groove',anchor='w')
        self.status_records_all.pack(fill='x',expand=0,side='left')
        self.status_records_all_configure = lambda x : self.status_records_all.configure(image = self.ico_records_all, text = x,compound='left')
        self.widget_tooltip(self.status_records_all,STR('All records in repository'))
        self.status_records_all.bind("<ButtonPress-1>", lambda event : self.unload_record() )
        self.status_records_all.bind("<Double-Button-1>", lambda event : self.unload_all_recods() )

        self.status_record=Label(status_frame,image=self.ico_empty,text='--',width=200,borderwidth=2,bg=self.bg_color,relief='groove',anchor='w')
        self.status_record.pack(fill='x',expand=0,side='left')
        self.status_record_configure = lambda x : self.status_record.configure(image = self.ico_record, text = x,compound='left')

        self.widget_tooltip(self.status_record,'Selected record')
        self.status_record.bind("<ButtonPress-1>", lambda event : self.record_info() )

        self.status_info = Label(status_frame,text='Initializing...',relief='sunken',borderwidth=1,bg=self.bg_color,anchor='w')
        self.status_info.pack(fill='x',expand=1,side='left')
        #self_status_info_configure = self.status_info.configure
        #self.status= lambda x : self_status_info_configure(text = x)

        self.status_info.bind("<ButtonPress-1>", lambda event : self.clip_copy_full_path_with_file() )
        self.widget_tooltip(self.status_info,STR('Click to copy full path'))

        self.search_toolbar_tooltip = lambda message : self.widget_tooltip(
            self.toolbar_buttons['search'],
            f'{message}\nCtrl+F',
            False,
        )
        self.search_toolbar_tooltip_default = STR('No search results\nClick to open search dialog.')

        ##############################################################################
        tree = self.tree = Treeview(self_main,takefocus=True,show=('tree','headings') )

        self.tree_set = tree.set

        self.tree_get_children = self.tree.get_children
        self.tree_focus = self.tree.focus

        self_org_label = self.org_label = {}

        self_org_label['#0']=STR('Name')
        self_org_label['size_h']=STR('Size')
        self_org_label['ctime_h']=STR('Time')
        self_org_label['free_h']=STR('Free')
        self_org_label['record_size_h']=STR('Rec size')
        self_org_label['scan_path']=STR('Scan path')
        self_org_label['cd_size_h']=STR('CD size')
        self_org_label['cd_refs_h']=STR('CD refs')
        self_org_label['fs_items_h']=STR('FS items')
        self.tree_column_tooltips={
            '#0':'Sort by record name.',
            'size_h':'Sort by total size of files found during scanning.',
            'ctime_h':'Sort by record creation time.',
            'free_h':'Sort by free space recorded during scanning.',
            'record_size_h':'Sort by the size of the record file.',
            'scan_path':'Sort by the path scanned for this record.',
            'cd_size_h':'Sort by the size of extracted Custom Data.',
            'cd_refs_h':'Sort by the number of Custom Data references.',
            'fs_items_h':'Sort by the number of file system items.',
        }

        tree["columns"]=(
            'data','record','opened','path','size','size_h','ctime','ctime_h',
            'free','free_h','kind','record_size','record_size_h','scan_path',
            'cd_size','cd_size_h','cd_refs','cd_refs_h','fs_items','fs_items_h',
        )
        tree["displaycolumns"]=tuple(
            column
            for column,key in (
                ('size_h',CFG_KEY_column_size),
                ('ctime_h',CFG_KEY_column_time),
                ('free_h',CFG_KEY_column_free),
                ('record_size_h',CFG_KEY_column_record_size),
                ('scan_path',CFG_KEY_column_scan_path),
                ('cd_size_h',CFG_KEY_column_cd_size),
                ('cd_refs_h',CFG_KEY_column_cd_refs),
                ('fs_items_h',CFG_KEY_column_fs_items),
            )
            if self.cfg.get(key)
        )
        self.real_display_columns=('#0',)+tuple(tree['displaycolumns'])

        tree_column = tree.column

        tree_column('#0', width=120, minwidth=100, stretch='yes')
        tree_column('size_h', width=110, minwidth=100, stretch='no',anchor='e')
        tree_column('ctime_h', width=150, minwidth=100, stretch='no',anchor='e')
        tree_column('free_h', width=100, minwidth=90, stretch='no',anchor='e')
        tree_column('record_size_h', width=78, minwidth=70, stretch='no',anchor='e')
        tree_column('scan_path', width=180, minwidth=110, stretch='no',anchor='w')
        tree_column('cd_size_h', width=72, minwidth=60, stretch='no',anchor='e')
        tree_column('cd_refs_h', width=60, minwidth=54, stretch='no',anchor='e')
        tree_column('fs_items_h', width=68, minwidth=58, stretch='no',anchor='e')

        tree_heading = tree.heading
        #tree_heading('#0',text='Name \u25B2',anchor='w')
        tree_heading('#0',text=STR('Name'),anchor='w')
        tree_heading('size_h',anchor='n',text=self_org_label['size_h'])
        tree_heading('ctime_h',anchor='n',text=self_org_label['ctime_h'])
        tree_heading('free_h',anchor='n',text=self_org_label['free_h'])
        tree_heading('record_size_h',anchor='n',text=self_org_label['record_size_h'])
        tree_heading('scan_path',anchor='w',text=self_org_label['scan_path'])
        tree_heading('cd_size_h',anchor='n',text=self_org_label['cd_size_h'])
        tree_heading('cd_refs_h',anchor='n',text=self_org_label['cd_refs_h'])
        tree_heading('fs_items_h',anchor='n',text=self_org_label['fs_items_h'])

        tree_yview = tree.yview
        self.tree_scrollbar = Scrollbar(self_main, orient='vertical', command=tree_yview,takefocus=False)

        tree.configure(yscrollcommand=self.tree_scrollbar_set)

        self.tree_scrollbar.pack(side='right',fill='y',expand=0)
        tree.pack(fill='both',expand=1, side='left')

        tree_tag_configure = tree.tag_configure

        tree_tag_configure(self.RECORD_RAW, foreground=self.col_record_raw)
        tree_tag_configure(self.RECORD, foreground=self.col_record)
        tree_tag_configure(self.SYMLINK, foreground='gray')
        tree_tag_configure(self.FOUND, foreground=self.col_found)

        self.biggest_file_of_path={}
        self.biggest_file_of_path_id={}

        self.iid_to_size={}

        self.popup = Menu(tree, tearoff=0,bg=self.bg_color)
        self.popup_unpost = self.popup.unpost
        self.popup.bind("<FocusOut>",lambda event : self.popup_unpost() )

        #######################################################################

        self.info_dialog_on_main = LabelDialog(self_main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
        self.info_dialog_on_main.geometry_key='info_main'

        self.progress_dialog_on_load = ProgressDialog(self_main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
        self.progress_dialog_on_load.geometry_key='progress_load'
        self.progress_dialog_on_load.command_on_close = self.progress_dialog_load_abort

        self.widget_tooltip(self.progress_dialog_on_load.abort_button,'',False)

        #######################################################################

        def file_cascade_post():
            self.file_cascade.delete(0,'end')
            if not self.block_processing_stack:
                self_file_cascade_add_command = self.file_cascade.add_command
                self_file_cascade_add_separator = self.file_cascade.add_separator

                self_file_cascade_add_command(label = STR('New record ...'),command = self.scan_dialog_show, accelerator="Ctrl+N",image = self.ico_record_new,compound='left')

                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Import record ...'), accelerator='Ctrl+I', command = self.record_import,image = self.ico_record_import,compound='left')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Import "Where Is It?" xml ...'), command = self.record_import_wii,image = self.ico_empty,compound='left')
                self_file_cascade_add_command(label = STR('Import "Cathy" data ...'), command = self.record_import_caf,image = self.ico_empty,compound='left')
                self_file_cascade_add_command(label = STR('Import "VVV" csv ...'), command = self.record_import_vvv,image = self.ico_empty,compound='left')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Search ...'),command = self.show_search_dialog, accelerator="Ctrl+F",image = self.ico_search,compound='left',state = 'normal' if librer_core.records else 'disabled')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Settings ...'),command = self.settings_show, accelerator="F12",image = self.ico_empty,compound='left',state = 'normal')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Clear Search Results'),command = self.clear_search_results, image = self.ico_empty,compound='left',state = 'normal' if self.any_valid_search_results else 'disabled')
                self_file_cascade_add_separator()
                self_file_cascade_add_command(label = STR('Exit'),command = self.exit,image = self_ico['exit'],compound='left')

        self.file_button=TkMenubutton(menubar,text=STR("File"),width=6,bg=self.bg_color,activebackground=self.bg_color,fg='black',activeforeground='black',relief='flat',bd=0,padx=5,pady=2,takefocus=False)
        self.file_button.pack(side='left')
        self.file_cascade= Menu(self.file_button,tearoff=0,bg=self.bg_color,fg='black',activebackground=self.bg_color,activeforeground='black',postcommand=file_cascade_post)
        self.file_button.configure(menu=self.file_cascade)
        self.menu_button_by_label['File']=self.file_button

        def help_cascade_post():
            self.help_cascade.delete(0,'end')
            if not self.block_processing_stack:

                self_help_cascade_add_command = self.help_cascade.add_command

                self_help_cascade_add_command(label = STR('About'),command=lambda : self.get_about_dialog().show(),accelerator="F1", image = self_ico['about'],compound='left')
                self_help_cascade_add_command(label = STR('License'),command=lambda : self.get_license_dialog().show(), image = self.ico_license,compound='left')

        self.help_button=TkMenubutton(menubar,text=STR("Help"),width=6,bg=self.bg_color,activebackground=self.bg_color,fg='black',activeforeground='black',relief='flat',bd=0,padx=5,pady=2,takefocus=False)
        self.help_button.pack(side='left')
        self.help_cascade= Menu(self.help_button,tearoff=0,bg=self.bg_color,fg='black',activebackground=self.bg_color,activeforeground='black',postcommand=help_cascade_post)
        self.help_button.configure(menu=self.help_cascade)
        self.menu_button_by_label['Help']=self.help_button

        Separator(menubar,orient='vertical').pack(side='left',fill='y',padx=4,pady=3)

        def add_toolbar_button(key,image,tooltip,command,side='left',shortcut=None):
            button=Button(menubar,image=image,command=command,style='Toolbutton',padding=1,takefocus=False)
            button.pack(side=side,padx=1,pady=1)
            self.toolbar_buttons[key]=button
            tooltip_text=STR(tooltip)
            if shortcut:
                tooltip_text += f'\n{shortcut}'
            self.widget_tooltip(button,tooltip_text)
            return button

        add_toolbar_button('new',self.ico_record_new,'New record ...',self.scan_dialog_show,shortcut='Ctrl+N')
        add_toolbar_button('import',self.ico_record_import,'Import record ...',self.record_import,shortcut='Ctrl+I')
        add_toolbar_button('new_group',self.ico_group_new,'New group ...',self.new_group,shortcut='F7')
        add_toolbar_button('assign_group',self.ico_group_assign,'Assign record to group ...',self.assign_to_group,shortcut='F6')
        add_toolbar_button('search',self.ico_search,'Search ...',self.show_search_dialog)
        self.search_toolbar_tooltip(self.search_toolbar_tooltip_default)

        # Pack from right to left so the visual order is About, License, Settings.
        add_toolbar_button('settings',self_ico['settings'],'Settings ...',self.settings_show,side='right',shortcut='F12')
        add_toolbar_button('license',self.ico_license,'License',lambda: self.get_license_dialog().show(),side='right')
        add_toolbar_button('about',self_ico['about'],'About',lambda: self.get_about_dialog().show(),side='right',shortcut='F1')
        self.toolbar_refresh()

        #######################################################################
        self.sel_item = None

        self_REAL_SORT_COLUMN = self.REAL_SORT_COLUMN={}

        self_REAL_SORT_COLUMN['#0'] = 'data'
        self_REAL_SORT_COLUMN['size_h'] = 'size'
        self_REAL_SORT_COLUMN['ctime_h'] = 'ctime'
        self_REAL_SORT_COLUMN['free_h'] = 'free'
        self_REAL_SORT_COLUMN['record_size_h'] = 'record_size'
        self_REAL_SORT_COLUMN['scan_path'] = 'scan_path'
        self_REAL_SORT_COLUMN['cd_size_h'] = 'cd_size'
        self_REAL_SORT_COLUMN['cd_refs_h'] = 'cd_refs'
        self_REAL_SORT_COLUMN['fs_items_h'] = 'fs_items'

        self_REAL_SORT_COLUMN_INDEX = self.REAL_SORT_COLUMN_INDEX = self.REAL_SORT_COLUMN_INDEX={}

        for disply_column in (
            '#0','size_h','ctime_h','free_h','record_size_h','scan_path',
            'cd_size_h','cd_refs_h','fs_items_h',
        ):
            self_REAL_SORT_COLUMN_INDEX[disply_column] = tree["columns"].index(self_REAL_SORT_COLUMN[disply_column])

        self_REAL_SORT_COLUMN_IS_NUMERIC = self.REAL_SORT_COLUMN_IS_NUMERIC = self.REAL_SORT_COLUMN_IS_NUMERIC={}

        self_REAL_SORT_COLUMN_IS_NUMERIC['#0'] = False
        self_REAL_SORT_COLUMN_IS_NUMERIC['size_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['ctime_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['free_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['record_size_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['scan_path'] = False
        self_REAL_SORT_COLUMN_IS_NUMERIC['cd_size_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['cd_refs_h'] = True
        self_REAL_SORT_COLUMN_IS_NUMERIC['fs_items_h'] = True

        try:
            self.column_sort_last_params = self.cfg_get(CFG_SORTING)
            if len(self.column_sort_last_params)!=7:
                raise

        except:
            #colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code
            self.column_sort_last_params=('#0',self_REAL_SORT_COLUMN_INDEX['#0'],self_REAL_SORT_COLUMN_IS_NUMERIC['#0'],0,0,1,2)

        try:
            self.column_sort_last_params_results = self.cfg_get(CFG_SORTING_RESULTS)
            if len(self.column_sort_last_params_results)!=7:
                raise

        except:
            #colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code
            self.column_sort_last_params_results=('#0',self_REAL_SORT_COLUMN_INDEX['#0'],self_REAL_SORT_COLUMN_IS_NUMERIC['#0'],0,0,1,2)
            #self.column_sort_last_params_results=('#0',self_REAL_SORT_COLUMN_INDEX_RESULTS['#0'],self_REAL_SORT_COLUMN_IS_NUMERIC['#0'],0,0,1,2)


        #######################################################################

        self.main_update()
        try:
            cfg_geometry=self.cfg_get(CFG_geometry)

            if cfg_geometry:
                self_main.geometry(cfg_geometry)
            else:
                x_offset = int(0.5*(self_main.winfo_screenwidth()-self_main.winfo_width()))
                y_offset = int(0.5*(self_main.winfo_screenheight()-self_main.winfo_height()))

                self_main.geometry(f'+{x_offset}+{y_offset}')

        except Exception as e:
            self.status(str(e))
            l_error(e)
            cfg_geometry = None

        self_main.deiconify()

        #prevent displacement
        if cfg_geometry :
            self_main.geometry(cfg_geometry)

        self.menu_disable()
        self.menubar_config(cursor='watch')
        self.main_config(cursor='watch')

        self.main_update()

        self.item_to_record={}
        self.record_to_item={}
        self.record_filename_to_record={}
        #self.item_to_data={}
        self.item_to_data_index={}

        #############################
        self_progress_dialog_on_load = self.progress_dialog_on_load
        self_progress_dialog_on_load_lab = self_progress_dialog_on_load.lab

        self_progress_dialog_on_load_progr1var = self_progress_dialog_on_load.progr1var
        self_progress_dialog_on_load_progr2var = self_progress_dialog_on_load.progr2var

        self_progress_dialog_on_load_lab_r1_config = self_progress_dialog_on_load.lab_r1.config
        self_progress_dialog_on_load_lab_r2_config = self_progress_dialog_on_load.lab_r2.config

        str_self_progress_dialog_on_load_abort_button = str(self_progress_dialog_on_load.abort_button)

        #############################

        self.tooltip_message[str_self_progress_dialog_on_load_abort_button]=STR('Abort loading.')
        self_progress_dialog_on_load.abort_button.configure(image=self.ico_cancel,text=STR('Abort'),compound='left')
        self_progress_dialog_on_load.abort_button.pack( anchor='center',padx=5,pady=5)

        self.action_abort=False
        self.action_abort_single=False
        self_progress_dialog_on_load.abort_button.configure(state='normal')

        self.status_info.configure(image='',text = STR('Checking records to load ...'))
        records_quant,records_size = librer_core.read_records_pre()

        load_errors = []

        self.groups_show()

        if records_quant:
            self.status_info.configure(image='',text = STR('Loading records ...'))

            read_thread=Thread(target=lambda : librer_core.threaded_read_records(load_errors),daemon=True)
            read_thread_is_alive = read_thread.is_alive

            self_progress_dialog_on_load.lab_l1.configure(text=STR('Records space:'))
            self_progress_dialog_on_load.lab_l2.configure(text=STR('Records number:'))
            self_progress_dialog_on_load.show(STR('Loading records'))

            self_progress_dialog_on_load_progr1var.set(0)
            self_progress_dialog_on_load_lab_r1_config(text='- - - -')
            self_progress_dialog_on_load_progr2var.set(0)
            self_progress_dialog_on_load_lab_r2_config(text='- - - -')

            wait_var=BooleanVar()
            wait_var.set(False)

            read_thread.start()

            bytes_to_str_records_size = bytes_to_str(records_size)
            fnumber_records_quant = fnumber(records_quant)

            self_progress_dialog_on_load_lab_r1_configure = self_progress_dialog_on_load.lab_r1.configure
            self_progress_dialog_on_load_lab_r2_configure = self_progress_dialog_on_load.lab_r2.configure
            self_progress_dialog_on_load_lab_0_configure = self_progress_dialog_on_load_lab[0].configure
            self_progress_dialog_on_load_lab_0_update = self_progress_dialog_on_load_lab[0].update

            self_progress_dialog_on_load_progr1var_set = self_progress_dialog_on_load_progr1var.set
            self_progress_dialog_on_load_progr2var_set = self_progress_dialog_on_load_progr2var.set

            self_main_after = self.main.after

            wait_var_set = wait_var.set
            wait_var_get = wait_var.get
            self_main_wait_variable = self.main.wait_variable

            #groups_expand = not bool(self.cfg.get(CFG_KEY_groups_collapse))

            self_single_record_show = self.single_record_show

            self_get_hg_ico=self.get_hg_ico

            last_load_progress_update=0
            while read_thread_is_alive() or librer_core.records_to_show :
                if librer_core.records_to_show:
                    new_rec,quant,size,file_name = librer_core.records_to_show.popleft()
                    now=perf_counter()
                    if now-last_load_progress_update>=0.1 or quant==records_quant:
                        self_progress_dialog_on_load_lab[2].configure(image=self_get_hg_ico())
                        self_progress_dialog_on_load_lab_r1_configure(text=bytes_to_str(size) + '/' + bytes_to_str_records_size)
                        self_progress_dialog_on_load_lab_r2_configure(text=fnumber(quant) + '/' + fnumber_records_quant)
                        self_progress_dialog_on_load_lab_0_configure(text=file_name[0:48])
                        self_progress_dialog_on_load_lab_0_update()
                        self_progress_dialog_on_load_progr1var_set(100*size/records_size)
                        self_progress_dialog_on_load_progr2var_set(100*quant/records_quant)
                        last_load_progress_update=now

                    self_single_record_show(new_rec,True)
                else:
                    self_main_after(25,lambda : wait_var_set(not wait_var_get()))
                    self_main_wait_variable(wait_var)

                if self.action_abort:
                    librer_core.abort()

            if not bool(self.cfg.get(CFG_KEY_groups_collapse)):
                for group in librer_core.groups:
                    group_item = self.group_to_item[group]
                    self.tree.item(group_item, open = True)

            for group in self.group_to_size_sum:
                self.single_group_update_size(group)
            self.update_records_stats()
            if not self.action_abort:
                self_progress_dialog_on_load_lab_r1_configure(text=f'{bytes_to_str(records_size)}/{bytes_to_str_records_size}')
                self_progress_dialog_on_load_lab_r2_configure(text=f'{fnumber(records_quant)}/{fnumber_records_quant}')
                self_progress_dialog_on_load_progr1var_set(100)
                self_progress_dialog_on_load_progr2var_set(100)

            #self.single_group_show(group)

            self_progress_dialog_on_load.hide(True)
            read_thread.join()

            if self.action_abort:
                self.info_dialog_on_main.show(STR('Records loading aborted','Restart Librer to gain full access to the recordset.'))

        self.column_sort(self.tree)

        if load_errors:
            import_required_errors=[error for error in load_errors if 'must be imported before loading from repository' in error]
            other_load_errors=[error for error in load_errors if error not in import_required_errors]
            if import_required_errors:
                error_paths = [Path(error.split(': ', 1)[-1]).name for error in import_required_errors]
                max_listed_records = 12
                listed_records = error_paths[:max_listed_records]
                message = STR('Older record format repository warning')
                message += '\n\n' + '\n'.join(f'• {record_name}' for record_name in listed_records)
                if len(error_paths) > max_listed_records:
                    message += '\n' + STR('Additional older records omitted').format(count=len(error_paths) - max_listed_records)
                self.show_older_format_notice(message)
            if other_load_errors:
                info_dialog=self.get_text_info_dialog()
                info_dialog.debug_record=None
                info_dialog.debug_save_button.configure(state='disabled')
                info_dialog.show(STR('Loading errors'),'\n\n'.join(other_load_errors) )
                self.store_text_dialog_fields(info_dialog)

        self.menu_enable()
        self.menubar_config(cursor='')
        self.main_config(cursor='')

        if items := self.tree.get_children():
            item = items[0]
            self.tree_focus(item)
            self.sel_item = item
            self.tree_item_focused(item)

        self.tree.focus_set()

        self.status(STR('Ready'))

        tree_bind = tree.bind
        self_main_unbind_class = self.main_unbind_class = self.main.unbind_class

        #self_main_unbind_class('Treeview', '<KeyPress-Up>')
        #self_main_unbind_class('Treeview', '<KeyPress-Down>')
        #self_main_unbind_class('Treeview', '<KeyPress-Next>')
        #self_main_unbind_class('Treeview', '<KeyPress-Prior>')
        #self_main_unbind_class('Treeview', '<KeyPress-space>')

        #self_main_unbind_class('Treeview', '<KeyPress-Return>')
        #self_main_unbind_class('Treeview', '<KeyPress-Left>')
        #self_main_unbind_class('Treeview', '<KeyPress-Right>')

        self.tree.unbind('<KeyPress-Return>')
        self.tree.unbind('<KeyPress-Left>')
        self.tree.unbind('<KeyPress-Right>')

        #self_main_unbind_class('Treeview', '<Double-Button-1>')

        tree_bind('<ButtonPress-1>', self.tree_on_mouse_button_press)
        tree_bind('<Double-Button-1>', self.double_left_button)
        tree_bind("<Motion>", self.motion_on_tree)
        tree_bind("<Leave>", lambda event : self.widget_leave())

        tree_bind('<KeyPress>', self.key_press )
        tree_bind('<KeyPress-Return>', self.key_press)
        tree_bind('<KeyPress-KP_Enter>', self.key_press)
        # A widget-level exact binding prevents ttk's class-level Right handler from toggling again.
        tree_bind('<KeyPress-Right>', self.key_press)
        tree_bind('<<TreeviewOpen>>', lambda event : self.open_item_with_update())
        tree_bind('<<TreeviewClose>>', lambda event : self.close_item())
        tree_bind('<ButtonPress-3>', self.context_menu_show)

        #tree_bind("<<TreeviewSelect>>", lambda event : self.tree_on_select() )

        tree_bind("<Configure>", lambda event : self.tree_configure())

        self_main_bind = self_main.bind

        self.tree.bind("<FocusOut>",lambda event : self.tree_focus_out() )
        self.tree.bind("<FocusIn>",lambda event : self.tree_focus_in() )

        # Do not forcibly unpost menus on a top-level FocusOut: posting a Tk
        # menu can itself move focus and immediately close it.
        # Tk already dismisses posted menus when the user clicks elsewhere.
        self_main_bind("<FocusIn>",lambda event : self.focusin() )

        bind_app_shortcut=self.bind_app_shortcut
        bind_app_shortcut('<KeyPress-F1>',lambda : self.get_about_dialog().show())
        bind_app_shortcut('<Control-n>',self.scan_dialog_show)
        bind_app_shortcut('<Control-N>',self.scan_dialog_show)

        bind_app_shortcut('<Control-f>',self.show_search_dialog)
        bind_app_shortcut('<Control-F>',self.show_search_dialog)

        bind_app_shortcut('<Control-e>',self.record_export)
        bind_app_shortcut('<Control-E>',self.record_export)

        bind_app_shortcut('<Control-i>',self.record_import)
        bind_app_shortcut('<Control-I>',self.record_import)

        bind_app_shortcut(
            '<Control-c>',self.clip_copy_full_path_with_file,
            ignore_text_input=True,
        )
        bind_app_shortcut(
            '<Control-C>',self.clip_copy_full_path_with_file,
            ignore_text_input=True,
        )

        #self_main_bind('<Alt-Return>', lambda event : self.record_info())
        #self_main_bind('<Return>', lambda event : self.show_customdata())

        bind_app_shortcut('<KeyPress-Delete>',self.delete_action,ignore_text_input=True)
        bind_app_shortcut('<F8>',self.delete_action)

        bind_app_shortcut('<F7>',self.new_group)

        bind_app_shortcut('<F6>',self.assign_to_group)
        bind_app_shortcut('<F5>',self.record_repack)

        bind_app_shortcut('<F3>',self.select_next_search_result)
        bind_app_shortcut('<F12>',self.settings_show)

        bind_app_shortcut('<Shift-F3>',self.select_previous_search_result)

        bind_app_shortcut('<F2>',self.alias_name)

        bind_app_shortcut('<BackSpace>',self.unload_record,ignore_text_input=True)
        bind_app_shortcut(
            '<Control-BackSpace>',self.unload_all_recods,
            ignore_text_input=True,
        )

        self_main.bind_class('TEntry', '<Control-a>', self.select_all)
        self_main.bind_class('TEntry', '<Control-A>', self.select_all)

        gc_collect()
        gc_enable()

        self.any_valid_search_results = False
        self.external_search_params_change=True

        self.temp_dir = mkdtemp()
        l_info(f'{self.temp_dir=}')

        self.processing_on()

        self.tree_configure()

        self.main.after_idle(self.get_scan_dialog)
        self.main.after_idle(self.restore_modeless_dialogs)
        self_main.mainloop()

    path_is_dropped=False


    type_info_or_help={}


    #######################################################################
    action_abort=False


    text_info_dialog_created = False
    text_custom_data_dialog_created = False
    custom_data_source_info_dialog_created = False

    simple_question_dialog_created = False


    scan_dialog_created = False


    progress_dialog_on_scan_created = False

    simple_progress_dialog_on_scan_created = False

    info_dialog_on_main_created = False

    info_dialog_on_settings_created = False

    info_dialog_on_scan_created = False

    text_dialog_on_scan_created = False

    text_ask_dialog_on_scan_created = False

    ask_dialog_on_scan_created = False

    progress_dialog_on_main_created = False

    progress_dialog_on_search_created = False


    repack_dialog_created = False


    cathy_import_dialog_created = False


    wii_import_dialog_created = False

    entry_ask_dialog_created = False

    foreign_import_dialog_created = False

    foreign_import_progress_dialog_created = False

    assign_to_group_dialog_created = False

    settings_dialog_created = False


    search_dialog_created = False

    search_results_dialog_created = False


    about_dialog_created = False

    license_dialog_created = False


    #@restore_status_line


    tooltip_show_after_tree=''
    tooltip_show_after_widget=''


    status_curr_text='-'
    status_curr_image='-'


    status=GuiNavigationMixin.status_main_win if windows else GuiNavigationMixin.status_main

    menu_state_stack=[]
    menu_state_stack_pop = menu_state_stack.pop
    menu_state_stack_append = menu_state_stack.append


        #self.menubar.update()


        #self.main.destroy()

    any_valid_search_results=False

    search_params_changed=True


    found_item_to_data={}


    all_records_search_results_sum=0
    all_records_search_results_can_show=False
    search_results_info=''

    #@restore_status_line


    KEY_DIRECTION={}
    KEY_DIRECTION['Prior']=-1
    KEY_DIRECTION['Next']=1
    KEY_DIRECTION['Up']=-1
    KEY_DIRECTION['Down']=1
    KEY_DIRECTION['Home']=1
    KEY_DIRECTION['End']=-1


    current_record = None
    current_group = None
    current_subpath_list = None

    visible_items=()
    visible_items_max_index=0
    visible_items_uptodate=False


    rows_all=0
    rows_offset_plus=0
    rows_offset_minus=0


    see_direction=0


            #self.tree_on_select()

#################################################


    sel_item = None


    last_assign_to_group_group = None


    #@logwrapper


    #@restore_status_line
    #@block_and_log
        #self.visible_items_uptodate=False


    scanning_in_progress=False


    search_result_record_index = 0
    search_result_navigation_current = None
    search_result_navigation_order = None
    search_result_navigation_sort = None


        #self.tree.update()


    new_created_record=None


    scan_path_2_records=defaultdict(set)


    folder_items=set()
    folder_items_clear=folder_items.clear
    folder_items_add=folder_items.add


if __name__ == "__main__":
    try:
        def running_in_flatpak():
            return "FLATPAK_ID" in environ

        print('running_in_flatpak:',running_in_flatpak())

        allocs, g1, g2 = gc_get_threshold()
        gc_set_threshold(100_000, g1*5, g2*10)

        LIBRER_FILE = normpath(__file__)
        LIBRER_DIR = dirname(LIBRER_FILE)

        is_frozen = bool(getattr(sys, 'frozen', False) or "__compiled__" in globals())

        LIBRER_EXECUTABLE_FILE = normpath(abspath(sys.argv[0] if running_in_flatpak() else sys.executable if is_frozen else sys.argv[0]))
        LIBRER_EXECUTABLE_DIR = dirname(LIBRER_EXECUTABLE_FILE)
        DATA_DIR = sep.join([LIBRER_EXECUTABLE_DIR,'data'])
        LOG_DIR = sep.join([LIBRER_EXECUTABLE_DIR,'logs'])

        execution_info='raw python script'

        from msgpack import __version__ as msgpack_version

        if windows:
            if is_frozen:
                record_exe = [path_join(LIBRER_EXECUTABLE_DIR,'record.exe')]
                execution_info='PyInstaller'
            else:
                # Use the same interpreter as the GUI. `python` may be absent
                # from PATH or point to a different installation on Windows.
                record_exe = [sys.executable,path_join(LIBRER_EXECUTABLE_DIR,'record.py')]
        else:

            if is_frozen:
                record_exe = [path_join(LIBRER_EXECUTABLE_DIR,'record')]
                execution_info='PyInstaller'

                if running_in_flatpak():
                    XDG_DATA_HOME = abspath(Path(environ['XDG_DATA_HOME']))

                    LOG_DIR = sep.join([XDG_DATA_HOME,'librer','logs'])
                    DATA_DIR = sep.join([XDG_DATA_HOME,'librer','data'])
                    execution_info='PyInstaller in Flatpak'
            else:
                record_exe = [sys.executable,path_join(LIBRER_EXECUTABLE_DIR,'record.py')]

        #print(f'{is_frozen=}\n{record_exe=}\n')

        #######################################################################

        VER_TIMESTAMP = get_ver_timestamp()

        log_file = strftime('%Y_%m_%d_%H_%M_%S',localtime_catched(time())) +'.txt'
        log=abspath(LOG_DIR + sep + log_file)

        Path(LOG_DIR).mkdir(parents=True,exist_ok=True)
        Path(DATA_DIR).mkdir(parents=True,exist_ok=True)

        print('log:',log)

        logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s', filename=log,filemode='w')

        l_info('LIBRER %s',VER_TIMESTAMP)
        l_info('executable: %s',LIBRER_EXECUTABLE_FILE)

        if not windows:
            if shutil_which("xdg-open") is not None:
                l_info("xdg-open is available")
            else:
                l_info("xdg-open is not available")

            ENV = environ.copy()

            LD_LIBRARY_PATH_ORIG = ENV.pop("LD_LIBRARY_PATH_ORIG", None)

            if LD_LIBRARY_PATH_ORIG is not None:
                l_info(f'{LD_LIBRARY_PATH_ORIG=}')
                ENV["LD_LIBRARY_PATH"] = LD_LIBRARY_PATH_ORIG
            else:
                l_info(f'NO LD_LIBRARY_PATH_ORIG')
                ENV.pop("LD_LIBRARY_PATH", None)

            ENV.pop("LD_PRELOAD", None)

        try:
            distro_info=Path(path_join(LIBRER_DIR,'distro.info.txt')).read_text(encoding='ASCII')
        except Exception as exception_1:
            l_error(exception_1)
            distro_info = 'Error. No distro.info.txt file.'


        package_versions = [
            ('MessagePack', package_version('msgpack', 'msgpack', msgpack_version)),
            ('Zstandard', package_version('zstandard', 'zstandard')),
            ('psutil', package_version('psutil', 'psutil')),
            ('dateparser', package_version('dateparser', 'dateparser')),
            ('Pympler', package_version('Pympler', 'pympler')),
            ('Send2Trash', package_version('Send2Trash', 'send2trash')),
        ]
        if 'tkinterdnd2' in sys.modules:
            package_versions.append(('tkinterdnd2', package_version('tkinterdnd2', 'tkinterdnd2')))

        package_versions_info = '\n'.join(f'{name:<12} {version}' for name,version in package_versions)
        distro_info+= (
            "\nTclVersion  " + str(TclVersion)
            + "\nTkVersion   " + str(TkVersion)
            + f'\n\n{package_versions_info}'
            + f'\n\nrecord file format version: {DATA_FORMAT_VERSION}'
            + f'\n\nExecutable:{execution_info}'
        )

        l_info('distro info:\n%s',distro_info)

        librer_core = LibrerCore(DATA_DIR,record_exe,logging)

        for _bind in (_bind_dialog_globals, _bind_import_globals, _bind_navigation_globals, _bind_record_globals):
            _bind(globals())

        Gui(getcwd())

    except Exception as e_main:
        print(e_main)
        l_error(e_main)
        sys.exit(1)
