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

"""GuiImportActions methods extracted from librer.py."""
from queue import Empty, Queue

from librer import *
from gui_decorators import block, block_and_log, key_press_guard, logwrapper, restore_status_line

class GuiImportActionsMixin:
    def format_progress_message(self,message):
        if message in (
            'Copying current-format record',
            'Loading record for conversion',
            'Decompressing filesystem',
            'Decompressing custom data',
            'Compressing converted record',
            'Adding record to repository',
        ):
            return STR(message)
        if message.startswith(('Serializing ','Compressing ')):
            action,component_info=message.split(' ',1)
            size_suffix=''
            if '\n' in component_info:
                component_name,progress=component_info.split('\n',1)
                size_suffix=f'\n{progress}'
            elif ' — ' in component_info:
                component_name,size=component_info.split(' — ',1)
                size_suffix=f' — {size}'
            else:
                component_name=component_info.removesuffix(' ...')
                size_suffix=' ...'
            component_name={
                'names':'record names',
                'codes':'file types and flags',
                'sizes':'file sizes',
                'mtimes':'modification times',
                'parents':'parent links',
                'cd_indexes':'custom data indexes',
                'cd':'custom data',
            }.get(component_name,component_name)
            return f'{STR(action)} {STR(component_name)}{size_suffix}'
        elif message.startswith('Copying '):
            component_name=message[len('Copying '):].removesuffix(' ...')
            return f'{STR("Copying")} {STR(component_name)} ...'
        progress_labels=(
            'Ordering directory entries',
            'Building filesystem parent index',
            'Merging custom data indexes and filesystem flags',
            'Sorting entries by code, size, and time',
            'Reindexing filesystem names, codes, sizes, times, and parents',
            'Reindexing custom data references',
        )
        for label in progress_labels:
            if message.startswith(label):
                return STR(label)+message[len(label):]
        return STR(message)

    def format_import_progress_message(self,message):
        formatted=self.format_progress_message(message)
        return ' — '.join(line.strip() for line in formatted.splitlines() if line.strip())

    def show_import_compression_progress(self,message):
        message=self.format_import_progress_message(message)
        self.status(message)
        self.main.update_idletasks()

    def show_older_format_notice(self, message):
        dialog = self.get_info_dialog_on_main()
        previous_label_style = {
            option: dialog.label.cget(option)
            for option in ('wraplength', 'justify', 'anchor')
        }
        dialog.label.configure(wraplength=640, justify='left', anchor='w')
        try:
            dialog.show(STR('Older record format'), message)
        finally:
            dialog.label.configure(**previous_label_style)

    @block
    def alias_name(self):
        item = self.sel_item

        is_group = bool(self.tree.tag_has(self.GROUP,item))
        is_record = bool(self.tree.tag_has(self.RECORD_RAW,item) or self.tree.tag_has(self.RECORD,item))

        if self.current_record and is_record:

            alias = librer_core.get_record_alias(self.current_record)

            alias_info = f' ({alias})' if alias else ''
            alias_init = alias if alias else self.current_record.header.label

            self.get_entry_ask_dialog().show(STR('Alias record name'),STR('New alias name for record') + ' "' + str(self.current_record.header.label) + '"' + str(alias_info) + ":",alias_init)

            if self.entry_ask_dialog.res_bool:
                alias = self.entry_ask_dialog.entry_val.get()
                if alias:
                    alias_error=librer_core.alias_record_name(self.current_record,alias)
                    if alias_error:
                        self.info_dialog_on_main.show(STR('Alias record name failed.'),alias_error)
                    else:
                        self.tree.item(item,text=alias)
        elif self.current_group and is_group:
            self.get_entry_ask_dialog().show(STR('Rename group'),STR("Group") + f" '{self.current_group}' " + STR("rename") + " :",self.current_group)

            if self.entry_ask_dialog.res_bool:
                rename = self.entry_ask_dialog.entry_val.get()
                if rename:
                    res2=librer_core.rename_group(self.current_group,rename)
                    if res2:
                        self.info_dialog_on_main.show(STR('Rename failed.'),res2)
                        self.alias_name()
                    else:
                        self.tree.item(item,text=rename)
                        self.current_group = rename
                        values = list(self.tree.item(item,'values'))
                        values[0]=rename
                        self.tree.item(item,values=values)

                        self.group_to_item[rename] = item
        else:
            pass
            #files/folders

        self.column_sort(self.tree)
    @restore_status_line
    @block
    def record_repack(self):
        group = None
        if self.current_group:
            group = self.current_group
        elif self.current_record :
            if group_temp:=librer_core.get_record_group(self.current_record):
                group = group_temp

        if self.current_record:
            if not self.current_record.load_header_info():
                self.info_dialog_on_main.show(
                    STR('Repacking failed'),
                    STR('Cannot load detailed record information.'),
                )
                return

            dialog = self.get_repack_dialog()

            record_label = self.current_record.header.label
            record_name = librer_core.get_record_name(self.current_record)

            self.repack_label_var.set(record_label if record_label==record_name else record_label + "(" + record_name + ")")

            self.repack_compr_var.set(self.current_record.header.compression_level)
            self.repack_compr_var_int.set(self.current_record.header.compression_level)

            self.repack_cd_cb.configure(state='normal' if self.current_record.header.items_cd else 'disabled')
            self.repack_cd_var.set(bool(self.current_record.header.items_cd))

            dialog.show()

            if self.repack_dialog_do_it:
                self.status(STR('Repacking record...'),do_log=False)
                if messages := librer_core.repack_record(self.current_record,self.repack_label_var.get(),self.repack_compr_var.get(),self.repack_cd_var.get(),self.single_record_show,group,progress_callback=self.show_import_compression_progress):
                    self.info_dialog_on_main.show(STR('Repacking failed'),'\n'.join(messages) )
                else:
                    self.find_clear()
                    self.info_dialog_on_main.show(STR('Repacking finished.'),STR('Check repacked record\nDelete original record manually if you want.'))
    def vvv_import(self,pathcatname):
        temp_set_raw=set()
        temp_set_raw_add=temp_set_raw.add
        try:
            with open(pathcatname, 'r', encoding="utf-8",newline='') as file:
                for rowdata in csv_reader(file, delimiter='|', quotechar='"'):
                    if rowdata:
                        temp_set_raw_add( tuple(rowdata) )
        except Exception as e_tot:
            print('vvv raw error:',e_tot)

        print('read - done, entries:',len(temp_set_raw))
        print('processing - 1')

        processed_paths={}
        processed_dates={}
        processed_sizes={}

        def process_path(path):
            if path in processed_paths:
                return processed_paths[path]
            else:
                res=processed_paths[path]=tuple(path.replace('\\','/').strip('/').split('/'))
                return res

        def process_date(date):
            if date in processed_dates:
                return processed_dates[date]
            else:
                try:
                    res=processed_dates[date]=int(mktime(parse_datetime(date).timetuple()))
                except:
                    print('time not parsed:',date)
                    res=processed_dates[date]=0
                return res

        def process_size(size):
            if size in processed_sizes:
                return processed_sizes[size]
            else:
                try:
                    res=processed_sizes[size]=int(size)
                except:
                    print('size not parsed:',size)
                    res=processed_sizes[size]=0
                return res

        temp_set=set()
        temp_set_add=temp_set.add
        i=0
        for rowdata in temp_set_raw:
            try:
                vol,path,name,size,ext,modtime,descr=rowdata

                temp_set_add( (vol,process_path(path),name,process_size(size),process_date(modtime),descr) )
            except Exception as lineex:
                print('skipped:',rowdata,lineex)
            i+=1

        data=defaultdict(set)
        for key,v0,v1,v2,v3,v4 in temp_set:
            data[key].add( (v0,v1,v2,v3,v4) )

        return data
    def caf_import(self,pathcatname):
        from binascii import b2a_hex
        from struct import calcsize, unpack

        l_info(f"caf_import:{pathcatname}")

        ulModus = 1000000000
        ulMagicBase = 500410407

        sVersion = 8

        try:
            buffer = open(pathcatname, 'rb')
        except:
            return

        buffer_read = buffer.read

        def readbuf(fmt):
            return unpack(fmt, buffer_read(calcsize(fmt)))[0]

        delim = b'\x00'

        def readstring():
            chars={}
            i=0
            while 1:
                chr = buffer_read(1)
                if chr == delim:
                    break
                else:
                    chars[i]=chr
                    i+=1

            try:
                return b''.join([chr for i,chr in sorted(chars.items(), key=lambda x: x[0]) ]).decode('latin1')

            except Exception as e:
                return str(e)

        ul = readbuf('<L')  # 4 bytes
        if ul > 0 and ul % ulModus == ulMagicBase:
            m_sVersion = int(ul/ulModus)
        else:
            buffer.close()
            l_info("Incorrect magic number for caf file",pathcatname, "(", ul % ulModus, ")")
            return

        if m_sVersion > 2:
            m_sVersion = readbuf('h')  # 2 bytes

        l_info(f'{m_sVersion=}')

        if m_sVersion > sVersion:
            l_info("Incompatible caf version for", pathcatname, "(", m_sVersion, ")")
            return

        m_timeDate = readbuf('<L')  # 4 bytes
        l_info(f'{m_timeDate=}')

        if m_sVersion >= 2:
            m_strDevice = readstring()
            l_info(f'{m_strDevice=}')

        m_strVolume = readstring()
        l_info(f'{m_strVolume=}')

        m_strAlias = readstring()
        l_info(f'{m_strAlias=}')

        # m_dwSerialNumber well, odd..
        bytesn = buffer.read(4)  # 4 bytes
        rawsn = b2a_hex(bytesn).decode().upper()
        sn = ''
        while rawsn:
            chunk = rawsn[-2:]
            rawsn = rawsn[:-2]
            sn += chunk
        m_dwSerialNumber = '%s-%s' % (sn[:4], sn[4:])

        l_info(f'{m_dwSerialNumber=}')

        if m_sVersion >= 4:
            m_strComment = readstring()
            l_info(f'{m_strComment=}')

        # m_fFreeSize - Starting version 1 the free size was saved
        if m_sVersion >= 1:
            m_fFreeSize = readbuf('<f')  # as megabytes (4 bytes)
        else:
            m_fFreeSize = -1  # unknow

        l_info(f'{m_fFreeSize=}')

        if m_sVersion >= 6:
            m_sArchive = readbuf('h')  # 2 bytes
            if m_sArchive == -1:
                m_sArchive = 0

            l_info(f'{m_sArchive=}')

        #useless
        #caf_folders_dict={}

        #########################################################
        lLen = readbuf('<l')  # 4 bytes
        l_info(f"Folders:{lLen}")

        for l in range(lLen):
            if l == 0 or m_sVersion <= 3:
                m_pszName = readstring()
            if m_sVersion >= 3:
                m_lFiles = readbuf('<l')  # 4 bytes
                m_dTotalSize = readbuf('<d')  # 8 bytes

            #caf_folders_dict[l]=(m_lFiles, m_dTotalSize)

        # files  : date, size, parentfolderid, filename
        # folder : date, -thisfolderid, parentfolderid, filename

        caf_names_dict=defaultdict(set)

        #########################################################
        lLen = readbuf('<l')  # 4 bytes
        l_info(f"Files:{lLen}")

        for l in range(lLen):
            date = readbuf('<L')
            if m_sVersion <= 6:
                m_lLength=readbuf('<l')
                m_sPathId = readbuf('H')
            elif m_sVersion == 7:
                m_lLength=readbuf('<q')
                m_sPathId = readbuf('H')
            elif m_sVersion == 8:
                m_lLength=readbuf('<q')
                m_sPathId = readbuf('<L')
            else:
                l_info("m_sVersion:{m_sVersion}")
                l_info("Aborting")
                break

            m_pszName = readstring()
            caf_names_dict[m_sPathId].add( (date, m_lLength, m_pszName) )

        buffer.close()

        return m_sVersion, m_timeDate, m_strDevice, m_strVolume, m_strAlias, m_dwSerialNumber, m_strComment, m_fFreeSize, m_sArchive, caf_names_dict
    @restore_status_line
    @block
    def record_import_vvv(self):
        initialdir = self.last_dir if self.last_dir else self.cwd

        group = None
        if self.current_group:
            group = self.current_group
        elif self.current_record :
            if group_temp:=librer_core.get_record_group(self.current_record):
                group = group_temp

        postfix = f' to group:{group}' if group else ''

        if import_filenames := askopenfilenames(initialdir=self.last_dir,parent = self.main,title=STR('Choose "VVV" exported data file') + postfix, filetypes=[(STR("CSV Files"),"*.csv"),(STR("All Files"),"*")]):
            self.last_dir = dirname(import_filenames[0])

            postfix=0

            for filename in import_filenames:
                self.status(f'{STR("Parsing VVV data...")} {basename(filename)}',do_log=False)
                data = self.vvv_import(filename)

                compression_level=self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
                info=f'Imported from VVV CSV: {filename}'
                #\n----------------+------------------------------------------------------------------------------------------------\n  creation time : {m_timeStr}\n  device        : {m_strDevice}\n  volume        : {m_strVolume}\n  alias         : {m_strAlias}\n  serial number : {m_dwSerialNumber}\n  comment       : {m_strComment}\n  free size     : {m_fFreeSize}\n  archive       : {m_sArchive}\n----------------+------------------------------------------------------------------------------------------------'

                label=path_splitext(basename(filename))[0]

                for volumename,volumeset in data.items():
                    try:
                        sub_res = librer_core.import_records_vvv(compression_level,postfix,label,volumename,volumeset,info,self.single_record_show,group,progress_callback=self.show_import_compression_progress)
                    except Exception as e1x:
                        print('e1x:',e1x)

                postfix+=1
    def caf_import_thread(self,import_filenames,res_dict):
        known_volumes=set()
        i=0
        for filename in import_filenames:
            res_dict[filename] = m_sVersion, m_timeDate, m_strDevice, m_strVolume, m_strAlias, m_dwSerialNumber, m_strComment, m_fFreeSize, m_sArchive, caf_names_dict = self.caf_import(filename)
            known_volumes.add(m_strVolume)
            self.cathy_import_known_disk_names_len=len(known_volumes)
            #self.cathy_import_files_counter=i
            #self.cathy_import_space
            i+=1
    def cathy_import_to_local(self):
        self.cathy_import_dialog_do_it=True
        self.cathy_import_dialog.hide(True)
    @restore_status_line
    @block
    def record_import_caf(self):
        initialdir = self.last_dir if self.last_dir else self.cwd

        def get_nice_table(rows, sep="   "):
            rows = [[str(c) for c in row] for row in rows]
            widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]

            return [sep.join(cell.ljust(widths[i]) for i,cell in enumerate(row)) for row in rows]

        group = None
        if self.current_group:
            group = self.current_group
        elif self.current_record :
            if group_temp:=librer_core.get_record_group(self.current_record):
                group = group_temp

        postfix = f' to group:{group}' if group else ''

        if import_filenames := askopenfilenames(initialdir=self.last_dir,parent = self.main,title=STR('Choose "Cathy" data file') + postfix, defaultextension=".caf",filetypes=[(STR("Cathy Files"),"*.caf"),(STR("All Files"),"*")]):
            self.last_dir = dirname(import_filenames[0])
            self.main.update()
            ###########################

            res_dict={}

            self.status(STR('Parsing Cathy files...'),do_log=False)
            self.cathy_import_known_disk_names_len=0
            cathy_import_thread=Thread(target=lambda : self.caf_import_thread(import_filenames,res_dict) ,daemon=True)
            cathy_import_thread_is_alive = cathy_import_thread.is_alive
            cathy_import_thread.start()

            dialog = self.get_progress_dialog_on_main()
            dialog.show(STR('Parsing file(s)'))
            dialog_update_lab_text = dialog.update_lab_text

            dialog_update_lab_text(2,'')

            wait_var=BooleanVar()
            wait_var_set = wait_var.set
            wait_var_set(False)
            wait_var_get = wait_var.get

            self_main_after = self.main.after
            self_main_wait_variable = self.main.wait_variable

            while cathy_import_thread_is_alive():
                known_volumes=self.cathy_import_known_disk_names_len
                dialog_update_lab_text(0,f'files:{fnumber(known_volumes).rjust(14)}')
                self.status(f'{STR("Parsing Cathy files...")} {fnumber(known_volumes)} {STR("volumes")}',do_log=False)
                #dialog_update_lab_text(1,f'files:{fnumber(self.cathy_import_files_counter).rjust(14)}' )
                #dialog_update_lab_text(2,f'space:{bytes_to_str(self.cathy_import_space).rjust(14)}')

                self_main_after(10,lambda : wait_var_set(not wait_var_get()))
                self_main_wait_variable(wait_var)
                #dialog_area_main_update()

            cathy_import_thread.join()
            dialog.hide(True)

            if not res_dict:
                self.info_dialog_on_main.show(STR('Cathy Import failed'),STR("No files / No folders"))
                return

            dialog = self.get_cathy_import_dialog()
            default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
            self.cathy_import_compr_var.set(default_compression)
            self.cathy_import_compr_var_int.set(default_compression)

            if len(import_filenames)>1:
                self.cathy_import_label_var.set('cathy-imported-multiple-files')
            else:
                self.cathy_import_label_var.set(f'cathy-imported-{Path(import_filenames[0]).stem}')

            #self.cathy_import_brief_label.configure(text=f'GATHERED DATA:\ndisks   : {fnumber(quant_disks).rjust(14)}\nfiles   : {fnumber(quant_files).rjust(14)}\nspace   : {bytes_to_str(librer_core.cathy_import_space).rjust(14)}')
            #\nfolders : {fnumber(quant_folders)}

            dialog.show()

            compression_level = self.cathy_import_compr_var.get()

            if self.cathy_import_dialog_do_it:
                postfix=0

                if self.cathy_import_separate.get():

                    for filename,(m_sVersion, m_timeDate, m_strDevice, m_strVolume, m_strAlias, m_dwSerialNumber, m_strComment, m_fFreeSize, m_sArchive, caf_names_dict) in res_dict.items():

                        m_timeStr = strftime('%Y/%m/%d %H:%M:%S',localtime_catched(m_timeDate))

                        caf_info=f'Imported from "Cathy" database: {filename}\n----------------+------------------------------------------------------------------------------------------------\n  version       : {m_sVersion}\n  creation time : {m_timeStr}\n  device        : {m_strDevice}\n  volume        : {m_strVolume}\n  alias         : {m_strAlias}\n  serial number : {m_dwSerialNumber}\n  comment       : {m_strComment}\n  free size     : {m_fFreeSize}\n  archive       : {m_sArchive}\n----------------+------------------------------------------------------------------------------------------------'

                        filenames_set={elem[2] for dir_elems in caf_names_dict.values() for elem in dir_elems}

                        label=path_splitext(basename(filename))[0]

                        postfix_str = ('00' + str(postfix))[-3:]
                        sub_res = librer_core.import_records_caf_do(compression_level,postfix_str,label,caf_names_dict,self.single_record_show,filenames_set,caf_info,group,progress_callback=self.show_import_compression_progress)
                        postfix+=1

                    self.find_clear()
                    self.column_sort(self.tree)
                    self.status('Cathy Import completed successfully.')

                else:
                    label = self.cathy_import_label_var.get()
                    self.status(f'importing {label} ... ')

                    filenames_set_multi=set()
                    caf_names_dict_dict={}

                    caf_info=[["Volume","Alias","Date","Device","Ser.Num.","Comment"]]

                    for filename,(m_sVersion, m_timeDate, m_strDevice, m_strVolume, m_strAlias, m_dwSerialNumber, m_strComment, m_fFreeSize, m_sArchive, caf_names_dict) in res_dict.items():
                        filenames_set={elem[2] for dir_elems in caf_names_dict.values() for elem in dir_elems}

                        info=','.join([section for section in (m_strDevice,m_strComment) if section])
                        semi_foolder_name=m_strVolume
                        if info:
                            semi_foolder_name+=" (" + info + ")"

                        caf_names_dict_dict[semi_foolder_name]=(caf_names_dict,m_sVersion, m_timeDate, m_strDevice, m_strVolume, m_strAlias, m_dwSerialNumber, m_strComment, m_fFreeSize, m_sArchive)

                        filenames_set_multi.add(semi_foolder_name)
                        filenames_set_multi.update(filenames_set)
                        caf_info.append( [m_strVolume,m_strAlias,strftime('%Y/%m/%d %H:%M:%S',localtime_catched(m_timeDate)),m_strDevice,m_dwSerialNumber,m_strComment] )

                    caf_info_str_main=get_nice_table(caf_info)
                    caf_info_str="================ Multiple Cathy database import ================\n" + caf_info_str_main[0] + "\n\n" + '\n'.join(caf_info_str_main[1:])
                    sub_res = librer_core.import_records_caf_do_multi(compression_level,label,caf_names_dict_dict,self.single_record_show,filenames_set_multi,caf_info_str,group,progress_callback=self.show_import_compression_progress)
    def wii_import_to_local(self):
        self.wii_import_dialog_do_it=True
        self.wii_import_dialog.hide(True)
    @restore_status_line
    @block
    def record_import_wii(self):
        initialdir = self.last_dir if self.last_dir else self.cwd
        self.wii_import_dialog_do_it= False

        group = None
        if self.current_group:
            group = self.current_group
        elif self.current_record :
            if group_temp:=librer_core.get_record_group(self.current_record):
                group = group_temp

        postfix = f' to group:{group}' if group else ''

        if import_filenames := askopenfilenames(initialdir=self.last_dir,parent = self.main,title=STR('Choose "Where Is It?" Report xml files to import') + postfix, defaultextension=".xml",filetypes=[(STR("XML Files"),"*.xml"),(STR("All Files"),"*")]):
            self.status(STR('Parsing WII files ... '))
            self.main.update()
            dialog = self.get_progress_dialog_on_main()

            self.last_dir = dirname(import_filenames[0])

            res_list = [None]
            #self.abort_list = [False]
            wii_import_thread=Thread(target=lambda : librer_core.import_records_wii_scan(import_filenames,res_list) ,daemon=True)
            wii_import_thread_is_alive = wii_import_thread.is_alive
            wii_import_thread.start()

            wait_var=BooleanVar()
            wait_var_set = wait_var.set
            wait_var_set(False)
            wait_var_get = wait_var.get

            dialog.show(STR('Parsing file(s)'))

            self_main_after = self.main.after
            self_main_wait_variable = self.main.wait_variable

            dialog_update_lab_text = dialog.update_lab_text
            #dialog_area_main_update = dialog.area_main.update

            while wii_import_thread_is_alive():
                dialog_update_lab_text(0,f'disks:{fnumber(librer_core.wii_import_known_disk_names_len).rjust(14)}')
                dialog_update_lab_text(1,f'files:{fnumber(librer_core.wii_import_files_counter).rjust(14)}' )
                dialog_update_lab_text(2,f'folders:{fnumber(librer_core.wii_import_folders_counter).rjust(14)}' )
                dialog_update_lab_text(3,f'space:{bytes_to_str(librer_core.wii_import_space).rjust(14)}')
                self.status(f'{STR("Parsing WII files ... ")} {fnumber(librer_core.wii_import_files_counter)} {STR("files")}',do_log=False)

                self_main_after(10,lambda : wait_var_set(not wait_var_get()))
                self_main_wait_variable(wait_var)
                #dialog_area_main_update()

            wii_import_thread.join()

            dialog.hide(True)

            if len(res_list[0])!=11:
                self.info_dialog_on_main.show(STR('Where Is It? Import failed'),str(res_list[0][1]))
                return

            quant_disks,quant_files,quant_folders,filenames_set,filenames_set_per_disk,wii_path_tuple_to_data,wii_path_tuple_to_data_per_disk,wii_paths_dict,wii_paths_dict_per_disk,cd_set,cd_set_per_disk = res_list[0]

            if quant_disks==0 or (quant_files==0 and quant_folders==0):
                self.info_dialog_on_main.show(STR('Where Is It? Import failed'),STR("No files / No folders"))
            else:
                ###########################
                dialog = self.get_wii_import_dialog()
                default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
                self.wii_import_compr_var.set(default_compression)
                self.wii_import_compr_var_int.set(default_compression)

                if len(import_filenames)>1:
                    self.wii_import_label_var.set('WII-imported-multiple-files')
                else:
                    self.wii_import_label_var.set(f'WII-imported-{Path(import_filenames[0]).stem}')

                self.wii_import_brief_label.configure(text=f'GATHERED DATA:\n\ndisks   : {fnumber(quant_disks).rjust(14)}\nfiles   : {fnumber(quant_files).rjust(14)}\nfiles   : {fnumber(quant_folders).rjust(14)}\nspace   : {bytes_to_str(librer_core.wii_import_space).rjust(14)}')
                #\nfolders : {fnumber(quant_folders)}

                dialog.show()

                compression_level = self.wii_import_compr_var.get()

                if self.wii_import_dialog_do_it:
                    postfix=0

                    if self.wii_import_separate.get():
                        res= []

                        for disk_name,wii_path_tuple_to_data_curr in wii_path_tuple_to_data_per_disk.items():
                            self.status(f'importing {disk_name} ... ')

                            label = disk_name
                            postfix_str = ('00' + str(postfix))[-3:]

                            sub_res = librer_core.import_records_wii_do(compression_level,postfix_str,label,quant_files,quant_folders,filenames_set_per_disk[disk_name],wii_path_tuple_to_data_curr,wii_paths_dict_per_disk[disk_name],cd_set_per_disk[disk_name],self.single_record_show,group,progress_callback=self.show_import_compression_progress)
                            postfix+=1
                            if sub_res:
                                res.append(sub_res)

                        if res:
                            self.info_dialog_on_main.show(STR('Where Is It? Import failed'),'\n'.join(res))
                        else:
                            ###########################
                            #self.info_dialog_on_main.show('Where Is It? Import','Successful.')
                            self.find_clear()
                            self.column_sort(self.tree)
                            self.status('Where Is It? Import completed successfully.')

                    else:
                        label = self.wii_import_label_var.get()
                        self.status(f'importing {label} ... ')

                        res = librer_core.import_records_wii_do(compression_level,postfix,label,quant_files,quant_folders,filenames_set,wii_path_tuple_to_data,wii_paths_dict,cd_set,self.single_record_show,group,progress_callback=self.show_import_compression_progress)

                        if res:
                            self.info_dialog_on_main.show(STR('Where Is It? Import failed'),res)
                        else:
                            ###########################
                            #self.info_dialog_on_main.show('Where Is It? Import','Successful.')
                            self.find_clear()
                            self.column_sort(self.tree)
                            self.status('Where Is It? Import completed successfully.')
    @block
    def record_import(self):
        #initialdir = self.last_dir if self.last_dir else self.cwd

        group = None
        if self.current_group:
            group = self.current_group
        elif self.current_record :
            if group_temp:=librer_core.get_record_group(self.current_record):
                group = group_temp

        postfix = STR('to group:') + str(group) if group else ''

        if import_filenames := askopenfilenames(
            initialdir=self.last_dir,
            parent=self.main,
            title=STR('Choose record files to import') + ' ' + postfix,
            defaultextension=RECORD_FILE_EXTENSION,
            filetypes=[
                (STR('Librer record files'),f'*{RECORD_FILE_EXTENSION}'),
                (STR('Legacy record files'),'*.dat'),
                (STR('All Files'),'*'),
            ],
        ):
            self.last_dir = dirname(import_filenames[0])
            compression_level = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
            progress_events = Queue()
            import_result = {'error': None, 'aborted': False}
            imported_records = []

            def update_import_progress(current, total, record_name, stage):
                progress_events.put(('progress', (current, total, record_name, stage)))

            def queue_imported_record(record):
                progress_events.put(('record', record))

            def run_import():
                try:
                    import_result['error'] = librer_core.import_records(
                        import_filenames,
                        queue_imported_record,
                        group,
                        update_import_progress,
                        compression_level=compression_level,
                    )
                except Exception as error:
                    import_result['error'] = str(error)
                    l_error('record import failed: %s', error)
                    l_error(''.join(format_stack()))
                finally:
                    import_result['aborted'] = librer_core.abort_action

            librer_core.abort_action = False
            import_thread = Thread(target=run_import, daemon=True)
            dialog = self.get_progress_dialog_on_main()

            def request_import_abort():
                self.status(STR('Abort pressed ...'))
                librer_core.abort()

            dialog.abort_button.configure(command=librer_core.abort, state='normal')
            dialog.command_on_close = request_import_abort
            for label_index in range(5):
                dialog.update_lab_text(label_index, '')
            dialog.show(STR('Importing records'))
            self.status(STR('Importing records'))
            import_thread.start()

            wait_var = BooleanVar(value=False)
            try:
                while import_thread.is_alive() or not progress_events.empty():
                    dialog.update_lab_image(2, self.get_hg_ico())
                    try:
                        event_type, event_data = progress_events.get_nowait()
                    except Empty:
                        self.main.after(40, lambda: wait_var.set(not wait_var.get()))
                        self.main.wait_variable(wait_var)
                        continue

                    if event_type == 'progress':
                        current, total, record_name, stage = event_data
                        display_stage=self.format_import_progress_message(stage)
                        self.status(f'{STR("Importing records")}: {fnumber(current)}/{fnumber(total)} | {record_name} | {display_stage}')
                        dialog.update_lab_text(0, f'{fnumber(current)}/{fnumber(total)}')
                        dialog.update_lab_text(1, record_name)
                        dialog.update_lab_text(3, display_stage)
                    else:
                        imported_records.append(event_data)
            finally:
                if import_thread.is_alive():
                    librer_core.abort()
                import_thread.join()
                import_result['aborted'] = import_result['aborted'] or librer_core.abort_action
                dialog.hide(True)
                dialog.command_on_close = self.progress_dialog_abort
                librer_core.abort_action = False

            if imported_records:
                for imported_record in imported_records:
                    self.single_record_show(imported_record,True)

                imported_groups=set()
                for imported_record in imported_records:
                    group=librer_core.get_record_group(imported_record)
                    imported_groups.add(group)
                    group_item=self.group_to_item.get(group)
                    if group_item:
                        self.tree.item(group_item,open=True)

                for group in imported_groups:
                    if group in self.group_to_size_sum:
                        self.single_group_update_size(group)

            self.find_clear()
            self.column_sort(self.tree)
            if imported_records:
                self.update_records_stats()
                last_record=imported_records[-1]
                last_item=self.record_to_item.get(last_record)
                if last_item:
                    self.tree.focus(last_item)
                    self.wrapped_see(last_item)
                    self.tree_on_select()
                self.main_update()
            if import_result['error']:
                self.info_dialog_on_main.show(STR('Import failed'), import_result['error'])
            elif import_result['aborted']:
                self.status(STR('Aborted'))
            else:
                self.status(STR('Import completed successfully.'))
    @restore_status_line
    @block
    def record_export(self):
        if self.current_record:
            initial_file=make_record_filename(self.current_record.header.label)
            if export_file_path := asksaveasfilename(
                initialdir=self.last_dir,
                parent=self.main,
                initialfile=initial_file,
                defaultextension=RECORD_FILE_EXTENSION,
                filetypes=[
                    (STR('Librer record files'),f'*{RECORD_FILE_EXTENSION}'),
                    (STR('All Files'),'*'),
                ],
            ):
                selected_stem=path_splitext(basename(export_file_path))[0]
                if RECORD_FILENAME_TIMESTAMP_RE.match(selected_stem):
                    export_file_path=path_join(
                        dirname(export_file_path),
                        selected_stem+RECORD_FILE_EXTENSION,
                    )
                else:
                    export_file_path=path_join(
                        dirname(export_file_path),
                        make_record_filename(selected_stem),
                    )
                self.last_dir = dirname(export_file_path)

                self.status(STR('Exporting record...'),do_log=False)
                export_res=librer_core.export_record(self.current_record,export_file_path)
                self.status(STR('Export finished.'),do_log=False)
                if export_res:
                    self.info_dialog_on_main.show(STR('Export failed'),export_res)
                else:
                    self.info_dialog_on_main.show(STR('Export'),STR('Completed successfully.'))

def bind_app_globals(namespace):
    """Refresh module globals after librer.py configures runtime paths."""
    globals().update(namespace)
