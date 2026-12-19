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

    def update_foreign_import_compression_labels(self,dialog,message):
        compression_message=message
        message_lines=message.splitlines()
        record_prefix=''
        if message_lines:
            prefix,separator,action=message_lines[0].rpartition(': ')
            if separator and action.startswith(('Serializing ','Compressing ')):
                record_prefix=f'{prefix}: '
                compression_message='\n'.join((action,*message_lines[1:]))

        formatted=self.format_progress_message(compression_message)
        lines=formatted.splitlines()
        stage_name=record_prefix+(lines[0] if lines else '')
        if compression_message.startswith('Serializing '):
            if not getattr(dialog,'import_compression_indeterminate',False):
                dialog.progr3.configure(mode='indeterminate')
                dialog.progr3.start(10)
                dialog.import_compression_indeterminate=True
            dialog.update_lab_text(0,stage_name)
            dialog.update_lab_text(1,'')
            dialog.lab_r3.configure(text='')
            return formatted

        if getattr(dialog,'import_compression_indeterminate',False):
            dialog.progr3.stop()
            dialog.progr3.configure(mode='determinate')
            dialog.import_compression_indeterminate=False

        numbers=''
        percentage=''
        if len(lines)>1:
            progress_line=lines[1]
            numbers,separator,percent_value=progress_line.rpartition(' (')
            if separator and percent_value.endswith(')'):
                percentage=percent_value[:-1]
            else:
                numbers=progress_line
        dialog.update_lab_text(0,stage_name)
        dialog.update_lab_text(1,numbers)
        dialog.update_lab_text(3,'')
        dialog.update_lab_text(4,'')
        try:
            percent=float(percentage.rstrip('%')) if percentage else 0
        except ValueError:
            percent=0
        percent=max(0,min(100,percent))
        dialog.progr3var.set(percent)
        dialog.lab_r3.configure(text=f'{percent:.2f}%' if percentage else '')
        return formatted

    @restore_status_line
    @block
    def record_import_foreign(self,command,import_filenames,default_label,title=None):
        """Run a foreign import in the record subprocess with GUI progress/abort."""
        if not import_filenames:
            return
        self.last_dir=dirname(import_filenames[0])

        choice_dialog=self.get_foreign_import_dialog()
        choice_dialog.group_combobox.configure(
            values=['',*sorted(librer_core.groups)],
            state='normal',
        )
        choice_dialog.show(
            title or STR('Import from external formats'),
            STR('Choose how to import the selected file(s):'),
            initial_name=default_label,
            compression=self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL),
            default_separate=(command=='import-vvv'),
            empty_name_message=STR('Enter a record name.'),
            initial_group=self.get_selected_tree_group(),
        )
        if not choice_dialog.res_bool:
            return

        separate=choice_dialog.res_separate
        label=choice_dialog.res_name
        compression_level=choice_dialog.res_compression
        self.record_import_subprocess_job(
            {
                'operation':'foreign',
                'command':command,
                'files':list(import_filenames),
                'separate':separate,
                'label':label,
                'compression':compression_level,
                'output_dir':librer_core.db_dir,
            },
            title or STR('Importing records'),
            target_group=choice_dialog.res_group,
        )

    def get_import_group_dialog(self):
        if not hasattr(self,'import_group_dialog'):
            self.import_group_dialog=ComboboxDialogQuestion(
                self.main,self.main_icon_tuple,self.bg_color,
                pre_show=self.pre_show,post_close=self.post_close,
            )
            self.import_group_dialog.geometry_key='import_group'
            self.import_group_dialog.combobox.configure(state='normal')
            self.import_group_dialog.button_ok.configure(text=STR('OK'))
            self.import_group_dialog.cancel_button.configure(text=STR('Cancel'))
            group_tooltip=STR('Type a group name to create it. Leave blank for no group.')
            self.widget_tooltip(self.import_group_dialog.combobox,group_tooltip)
        return self.import_group_dialog

    def choose_import_group(self,initial_group=None):
        dialog=self.get_import_group_dialog()
        dialog.combobox.configure(
            values=['',*sorted(librer_core.groups)],
            state='normal',
        )
        dialog.show(
            STR('Import records'),
            STR('Choose a group for the imported records. Leave blank for no group.'),
            initial_group or '',
        )
        if not dialog.res_bool:
            return False,None
        return True,dialog.entry_val.get() or None

    def assign_imported_records_to_group(self,records,target_group):
        if isinstance(target_group,str) and target_group not in librer_core.groups:
            target_group=target_group.strip()
        elif not isinstance(target_group,str):
            target_group=None
        target_group=target_group or None
        errors=[]
        if target_group and target_group not in librer_core.groups:
            error=librer_core.create_new_group(target_group,self.single_group_show)
            if error:
                errors.append(error)
                return errors

        for record in records:
            current_group=librer_core.get_record_group(record)
            if current_group==target_group:
                continue
            if target_group:
                error=librer_core.assign_new_group(record,target_group)
            elif current_group:
                error=librer_core.remove_record_from_group(record)
            else:
                error=None
            if error:
                message=f'cannot assign imported record {record.file_name!r}: {error}'
                l_error(message)
                errors.append(message)
        return errors

    def record_import_subprocess_job(self,config,title,target_group=None):
        imported_records=[]
        import_state={'error':None,'aborted':False}

        def collect_record(record):
            imported_records.append(record)

        def run_import():
            try:
                librer_core.run_import_subprocess(
                    self.temp_dir,collect_record,config,
                )
            except Exception as error:
                import_state['error']=str(error)
                l_error('record import failed: %s',error)
                l_error(''.join(format_stack()))
            finally:
                import_state['error']=import_state['error'] or librer_core.import_error
                import_state['aborted']=(
                    import_state['aborted']
                    or librer_core.abort_action
                    or librer_core.import_aborted
                )

        librer_core.abort_action=False
        import_thread=Thread(target=run_import,daemon=True)

        dialog=self.get_foreign_import_progress_dialog()
        dialog.abort_button.configure(command=self.progress_dialog_abort,state='normal')
        dialog.command_on_close=self.progress_dialog_abort
        dialog.progr1var.set(0)
        dialog.progr3var.set(0)
        dialog.progr3.stop()
        dialog.progr3.configure(mode='determinate')
        dialog.import_compression_indeterminate=False
        dialog.lab_r1.configure(text='')
        dialog.lab_r3.configure(text='')
        dialog.lab_l1.configure(text=STR('Records:'))
        dialog.lab_l3.configure(text=STR('Compression:'))

        for label_index in range(5):
            dialog.update_lab_text(label_index,'')
        dialog.show(title or STR('Importing records'))
        self.status(title or STR('Importing records'))
        import_thread.start()

        wait_var=BooleanVar(value=False)
        prev_stage=-1

        try:
            while import_thread.is_alive():
                if self.action_abort:
                    librer_core.abort()
                    self.action_abort=False

                stage=librer_core.stage
                if prev_stage!=stage:
                    prev_stage=stage
                    dialog.progr1var.set(0)
                    dialog.progr3var.set(0)
                    dialog.lab_r1.configure(text='')
                    dialog.lab_r3.configure(text='')
                    if getattr(dialog,'import_compression_indeterminate',False):
                        dialog.progr3.stop()
                        dialog.import_compression_indeterminate=False
                    dialog.progr3.configure(mode='determinate')
                    dialog.update_lab_text(0,'')
                    dialog.update_lab_text(1,'')
                    dialog.update_lab_text(3,'')
                    dialog.update_lab_text(4,'')
                    stage_title={
                        0:STR('Importing records (parsing)'),
                        1:STR('Importing records (building)'),
                        4:STR('Importing records (compression)'),
                        5:STR('Finishing import'),
                    }.get(stage)
                    if stage_title:
                        dialog.widget.title(stage_title)
                        self.status(stage_title,do_log=False)

                record_count=getattr(librer_core,'import_record_count',0)
                message=getattr(librer_core,'stdout_info_line_current','')
                if stage==0:
                    parse_current=getattr(librer_core,'import_parse_current_bytes',0)
                    parse_total=getattr(librer_core,'import_parse_total_bytes',0)
                    file_index=getattr(librer_core,'import_parse_file_index',0)
                    file_count=getattr(librer_core,'import_parse_file_count',0)
                    dialog.lab_l1.configure(text=STR('Files:'))
                    if file_count:
                        file_percent=(
                            100*parse_current/parse_total if parse_total else 0
                        )
                        file_percent=max(0,min(100,file_percent))
                        overall_percent=100*(
                            (max(0,file_index-1)+file_percent/100)/file_count
                        )
                        dialog.progr1var.set(overall_percent)
                        dialog.lab_r1.configure(text=f'{file_index} / {file_count}')
                        dialog.update_lab_text(
                            1,
                            f'{bytes_to_str(parse_current)} / {bytes_to_str(parse_total)}',
                        )
                    else:
                        dialog.progr1var.set(0)
                        dialog.lab_r1.configure(text='')
                    dialog.progr3var.set(0)
                    dialog.lab_r3.configure(text='')
                    display=self.format_import_progress_message(message)
                    dialog.update_lab_text(0,display)
                    self.status(f'{STR("Importing records (parsing)")}: {display}',do_log=False)
                else:
                    expected_records=getattr(
                        librer_core,'import_records_expected',None,
                    )
                    dialog.lab_l1.configure(text=STR('Records:'))
                    if expected_records is not None:
                        if expected_records:
                            dialog.progr1var.set(
                                100*min(record_count,expected_records)/expected_records
                            )
                        else:
                            dialog.progr1var.set(0)
                        dialog.lab_r1.configure(
                            text=f'{fnumber(record_count)} / {fnumber(expected_records)}'
                        )
                    else:
                        dialog.progr1var.set(0)
                        dialog.lab_r1.configure(text=f'{fnumber(record_count)} / ?')
                    first_message_line=message.splitlines()[0] if message else ''
                    compression_action=first_message_line.rsplit(': ',1)[-1]
                    is_compression_progress=(
                        stage==4
                        or compression_action.startswith(('Serializing ','Compressing '))
                    )
                    if is_compression_progress and message:
                        self.update_foreign_import_compression_labels(dialog,message)
                        self.status(
                            f'{STR("Importing records (compression)")} — {self.format_import_progress_message(message)}',
                            do_log=False,
                        )
                    else:
                        if getattr(dialog,'import_compression_indeterminate',False):
                            dialog.progr3.stop()
                            dialog.import_compression_indeterminate=False
                        dialog.progr3.configure(mode='determinate')
                        dialog.progr3var.set(0)
                        dialog.lab_r3.configure(text='')
                        display=self.format_import_progress_message(message)
                        dialog.update_lab_text(0,display)
                        self.status(f'{STR("Importing records")}: {display}',do_log=False)

                dialog.update_lab_image(2,self.get_hg_ico())
                self.main.after(25,lambda : wait_var.set(not wait_var.get()))
                self.main.wait_variable(wait_var)
        finally:
            if import_thread.is_alive():
                librer_core.abort()
            import_thread.join()
            import_state['error']=import_state['error'] or librer_core.import_error
            import_state['aborted']=(
                import_state['aborted']
                or librer_core.abort_action
                or librer_core.import_aborted
            )
            librer_core.abort_action=False
            if getattr(dialog,'import_compression_indeterminate',False):
                dialog.progr3.stop()
                dialog.import_compression_indeterminate=False
            dialog.progr3.configure(mode='determinate')
            dialog.hide(True)
            dialog.command_on_close=self.progress_dialog_abort

        group_errors=[]
        if imported_records:
            group_errors=self.assign_imported_records_to_group(
                imported_records,target_group,
            )
            for imported_record in imported_records:
                if imported_record.decompressed_filestructure:
                    imported_record.unload_filestructure()
                if imported_record.decompressed_customdata:
                    imported_record.unload_customdata()
                self.single_record_show(imported_record,True)
            imported_groups=set()
            for imported_record in imported_records:
                imported_group=librer_core.get_record_group(imported_record)
                imported_groups.add(imported_group)
                group_item=self.group_to_item.get(imported_group)
                if group_item:
                    self.tree.item(group_item,open=True)
            for imported_group in imported_groups:
                if imported_group in self.group_to_size_sum:
                    self.single_group_update_size(imported_group)

        self.clear_search_results()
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

        if import_state['error']:
            self.info_dialog_on_main.show(STR('Import failed'),import_state['error'])
        elif import_state['aborted']:
            self.status(STR('Aborted'))
        else:
            self.status(STR('Import completed successfully.'))
        if group_errors:
            self.info_dialog_on_main.show(
                STR('Group assignment failed'),
                '\n'.join(group_errors),
            )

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
                    self.clear_search_results()
                    self.info_dialog_on_main.show(STR('Repacking finished.'),STR('Check repacked record\nDelete original record manually if you want.'))
    @restore_status_line
    @block
    def record_import_vvv(self):
        initialdir = self.last_dir if self.last_dir else self.cwd

        group=self.get_selected_tree_group()

        postfix = f' to group:{group}' if group else ''

        if import_filenames := askopenfilenames(initialdir=self.last_dir,parent = self.main,title=STR('Choose "VVV" exported data file') + postfix, filetypes=[(STR("CSV Files"),"*.csv"),(STR("All Files"),"*")]):
            self.last_dir = dirname(import_filenames[0])
            default_label = path_splitext(basename(import_filenames[0]))[0] if len(import_filenames)==1 else 'vvv-imported'
            self.record_import_foreign('import-vvv', import_filenames, default_label, STR('Import VVV CSV data'))
    def cathy_import_to_local(self):
        self.cathy_import_dialog_do_it=True
        self.cathy_import_dialog.hide(True)
    @restore_status_line
    @block
    def record_import_caf(self):
        initialdir = self.last_dir if self.last_dir else self.cwd

        group=self.get_selected_tree_group()

        postfix = f' to group:{group}' if group else ''

        if import_filenames := askopenfilenames(initialdir=self.last_dir,parent = self.main,title=STR('Choose "Cathy" data file') + postfix, defaultextension=".caf",filetypes=[(STR("Cathy Files"),"*.caf"),(STR("All Files"),"*")]):
            self.last_dir = dirname(import_filenames[0])
            default_label = path_splitext(basename(import_filenames[0]))[0] if len(import_filenames)==1 else 'cathy-imported'
            self.record_import_foreign('import-cathy', import_filenames, default_label, STR('Import Cathy database'))
    def wii_import_to_local(self):
        self.wii_import_dialog_do_it=True
        self.wii_import_dialog.hide(True)
    @restore_status_line
    @block
    def record_import_wii(self):
        initialdir = self.last_dir if self.last_dir else self.cwd
        
        group=self.get_selected_tree_group()

        postfix = f' to group:{group}' if group else ''

        if import_filenames := askopenfilenames(initialdir=self.last_dir,parent = self.main,title=STR('Choose "Where Is It?" Report xml files to import') + postfix, defaultextension=".xml",filetypes=[(STR("XML Files"),"*.xml"),(STR("All Files"),"*")]):
            self.last_dir = dirname(import_filenames[0])
            default_label = path_splitext(basename(import_filenames[0]))[0] if len(import_filenames)==1 else 'WII-imported'
            self.record_import_foreign('import-wii', import_filenames, default_label, STR('Import Where Is It? data'))
    @restore_status_line
    @block
    def record_import(self):
        group=self.get_selected_tree_group()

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
            confirmed,target_group=self.choose_import_group(group)
            if not confirmed:
                return
            self.record_import_subprocess_job(
                {
                'operation':'records',
                'files':list(import_filenames),
                'output_dir':librer_core.db_dir,
                'compression':self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL),
                },
                STR('Importing records'),
                target_group=target_group,
            )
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

    @restore_status_line
    @block
    def record_debug_save(self):
        record=getattr(getattr(self,'text_info_dialog',None),'debug_record',None)
        if not record:
            return

        directory=askdirectory(
            title=STR('Select Directory'),
            initialdir=self.last_dir,
            parent=self.main,
        )
        if not directory:
            return

        self.last_dir=directory
        self.status(STR('Saving debug record components...'),do_log=False)
        self.main.update_idletasks()

        save_res=librer_core.save_debug_components(record,directory)
        if save_res:
            self.info_dialog_on_main.show(STR('Debug save failed'),save_res)
        else:
            self.info_dialog_on_main.show(STR('Debug save'),STR('Completed successfully.'))

def bind_app_globals(namespace):
    """Refresh module globals after librer.py configures runtime paths."""
    globals().update(namespace)
