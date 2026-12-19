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

"""GuiRecords methods extracted from librer.py."""
from os import stat as os_stat
from queue import Empty, Full, Queue
from threading import Thread
from tkinter import TclError

from librer import *
from gui_decorators import block, block_and_log, key_press_guard, logwrapper, restore_status_line

class GuiRecordsMixin:
    def scan_wrapper(self):
        gc_disable()
        gc_collect()

        # Resolve the target from the current tree context when the user
        # starts the scan. The dialog's saved value may be stale if selection
        # changed while the scan dialog was open.
        group=self.get_selected_tree_group()

        path_to_scan_from_entry = str(abspath(self.path_to_scan_entry_var.get()))

        old_records_to_remove=self.scan_path_2_records.get(path_to_scan_from_entry,[]) if self.cfg.get(CFG_KEY_check_duplicate_path) else []

        if self.scanning_in_progress:
            l_warning('scan_wrapper collision')
            return

        if self.scan_label_entry_var.get()=='':
            self.scan_label_entry_var.set(platform_node() + ':' + path_to_scan_from_entry )
            #self.get_info_dialog_on_scan().show('Error. Empty label.','Set internal label.')
            #return

        self.scanning_in_progress=True

        compression_level = self.scan_compr_var_int.get()
        max_subprocesses = self.scan_max_subprocesses_var_int.get()

        try:
            if self.scan(compression_level,max_subprocesses,group):
                self.scan_dialog_hide_wrapper()

                if self.new_created_record:
                    if group and librer_core.get_record_group(self.new_created_record)!=group:
                        assign_error=librer_core.assign_new_group(self.new_created_record,group)
                        if assign_error:
                            l_error(f'cannot assign created record to group {group!r}: {assign_error}')
                            self.info_dialog_on_main.show(STR('Group assignment failed'),assign_error)

                    self.single_record_show(self.new_created_record)

                    if old_records_to_remove:
                        self.resolve_duplicate_scan_records(old_records_to_remove,self.new_created_record)

                    new_created_record_item=self.record_to_item[self.new_created_record]

                    self.select_and_focus(new_created_record_item)
                    self.tree.focus(new_created_record_item)
                    self.wrapped_see(new_created_record_item)
                    self.tree_on_select()

                    self.new_created_record=None

        except Exception as e:
            l_error(f'scan_wraper: {e}')
            self.status(f'scan_wraper {e}')
            self.scan_dialog_hide_wrapper()

        self.scanning_in_progress=False
        gc_collect()
        gc_enable()
    def scan_dialog_hide_wrapper(self):
        self.path_is_dropped=False

        self.scan_dialog.hide()
        self.tree.focus_set()

        self.tree_on_select()
    @restore_status_line
    @logwrapper
    def scan(self,compression_level,max_subprocesses,group=None):
        path_to_scan_raw = self.path_to_scan_entry_var.get().strip()

        if not path_to_scan_raw:
            self.get_info_dialog_on_scan().show('Error. ' + STR('No paths to scan.'),STR('Add paths to scan.'))
            return False

        path_to_scan_from_entry = normpath(abspath(path_to_scan_raw))
        if not isdir(path_to_scan_from_entry):
            self.get_info_dialog_on_scan().show(
                STR('Invalid scan path'),
                STR('The scan path does not exist or is not a directory.')
            )
            return False

        #weryfikacja
        for e in range(self.CDE_ENTRIES_MAX):
            if self.CDE_use_var_list[e].get():
                mask = self.CDE_mask_var_list[e].get().strip()
                if not mask:
                    self.get_info_dialog_on_scan().show(STR('Wrong mask expression'),STR('Empty mask nr') + f':{e+1}.')
                    return False
                exe = self.CDE_executable_var_list[e].get().strip()
                if not exe:
                    self.get_info_dialog_on_scan().show(STR('Wrong executable'),STR('Empty executable nr') + f':{e+1}.')
                    return False

                #PARAM_INDICATOR_SIGN

                executable = self.CDE_executable_var_list[e].get()
                parameters = self.CDE_parameters_var_list[e].get()
                shell = self.CDE_shell_var_list[e].get()

                command,command_info = get_command(executable,parameters,'dummy full_file_path',shell)

        all_timeout_set = True
        for e in range(self.CDE_ENTRIES_MAX):
            if self.CDE_use_var_list[e].get():
                timeout = self.CDE_timeout_var_list[e].get().strip()

                try:
                    timeout_int = int(timeout)
                except:
                    all_timeout_set = False

        if not all_timeout_set:
            ask_dialog = self.get_ask_dialog_on_scan()
            ask_dialog.show(STR('CDE Timeout not set'),STR('Continue without Custom Data Extractor timeout ?'))

            if not ask_dialog.res_bool:
                return False


        self.last_dir = path_to_scan_from_entry

        new_label = self.scan_label_entry_var.get()

        self.main_update()

        #############################
        self_progress_dialog_on_scan = self.progress_dialog_on_scan = self.get_progress_dialog_on_scan()
        self_progress_dialog_on_scan_area_main_update = self_progress_dialog_on_scan.area_main.update

        self_progress_dialog_on_scan_progr1var = self_progress_dialog_on_scan.progr1var
        self_progress_dialog_on_scan_progr2var = self_progress_dialog_on_scan.progr2var
        self_progress_dialog_on_scan_progr3var = self_progress_dialog_on_scan.progr3var

        self_progress_dialog_on_scan_lab_r1_config = self_progress_dialog_on_scan.lab_r1.config
        self_progress_dialog_on_scan_lab_r2_config = self_progress_dialog_on_scan.lab_r2.config
        self_progress_dialog_on_scan_lab_r3_config = self_progress_dialog_on_scan.lab_r3.config

        str_self_progress_dialog_on_scan_abort_button = str(self_progress_dialog_on_scan.abort_button)
        str_self_progress_dialog_on_scan_abort_single_button = str(self_progress_dialog_on_scan.abort_single_button)

        self_progress_dialog_on_scan.abort_single_button.pack_forget()
        #############################

        self_tooltip_message = self.tooltip_message
        self_configure_tooltip = self.configure_tooltip

        self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('If you abort at this stage,\nData record will not be created.')
        self_progress_dialog_on_scan.abort_button.configure(image=self.ico_abort,text=STR("Cancel"),compound='left',width=15)

        self.scan_dialog.widget.update()

        self.action_abort=False
        self_progress_dialog_on_scan.abort_button.configure(state='normal')

        self_progress_dialog_on_scan.lab_l1.configure(text=STR('CDE Total space:'))
        self_progress_dialog_on_scan.lab_l2.configure(text=STR('CDE Files number:'))

        self_progress_dialog_on_scan_update_lab_text = self.progress_dialog_on_scan.update_lab_text
        self_progress_dialog_on_scan_update_lab_image = self_progress_dialog_on_scan.update_lab_image
        self_ico_empty = self.ico_empty

        self_progress_dialog_on_scan_update_lab_text(1,'')
        self_progress_dialog_on_scan_update_lab_image(2,self_ico_empty)
        self_progress_dialog_on_scan_update_lab_text(3,'')
        self_progress_dialog_on_scan_update_lab_text(4,'')

        self_progress_dialog_on_scan.show(STR('Creating new data record (scanning)'))
        self.status(STR('Creating new data record (scanning)'),do_log=False)

        local_bytes_to_str = bytes_to_str

        self_progress_dialog_on_scan_progr1var.set(0)
        self_progress_dialog_on_scan_lab_r1_config(text='- - - -')
        self_progress_dialog_on_scan_progr2var.set(0)
        self_progress_dialog_on_scan_lab_r2_config(text='- - - -')
        self_progress_dialog_on_scan_progr3var.set(0)
        self_progress_dialog_on_scan_lab_r3_config(text='')

        wait_var=BooleanVar()
        wait_var.set(False)

        self_progress_dialog_on_scan_update_lab_text(2,'')

        any_cde_enabled=False
        cde_sklejka_list=[]
        cde_list=[]

        for e in range(self.CDE_ENTRIES_MAX):
            mask = self.CDE_mask_var_list[e].get().strip()
            smin = self.CDE_size_min_var_list[e].get().strip()
            smax = self.CDE_size_max_var_list[e].get().strip()
            exe = self.CDE_executable_var_list[e].get().strip()
            pars = self.CDE_parameters_var_list[e].get().strip()
            shell = self.CDE_shell_var_list[e].get()
            timeout = self.CDE_timeout_var_list[e].get().strip()
            crc = self.CDE_crc_var_list[e].get()

            smin_int = str_to_bytes(smin)
            smax_int = str_to_bytes(smax)

            try:
                timeout_int = int(timeout)
            except:
                timeout_int = None

            line_list = [
            '1' if self.CDE_use_var_list[e].get() else '0',
            mask,
            smin,
            smax,
            exe,
            pars,
            '1' if shell else '0',
            timeout,
            '1' if self.CDE_crc_var_list[e].get() else '0' ]

            cde_sklejka_list.append(line_list)

            if self.CDE_use_var_list[e].get():
                any_cde_enabled=True

                cde_list.append( (
                    tuple([elem.strip() for elem in mask.split(',')]),
                    bool(smin_int>=0),
                    smin_int,
                    bool(smax_int>=0),
                    smax_int,
                    exe,
                    pars,
                    shell,
                    timeout_int,
                    crc ) )

        self.cfg.set(CFG_KEY_CDE_SETTINGS,cde_sklejka_list)

        check_dev = self.single_device.get()

        #################################################################################################################################################

        include_hidden=self.cfg.get(CFG_KEY_include_hidden)
        #exclude=tuple(self.cfg_get(CFG_EXCLUDE).split(';' if windows else ':'))
        exclude=self.cfg_get(CFG_EXCLUDE)

        try:
            file=path_join(self.temp_dir,SCAN_JSON_FILE)
            l_info(f'writing file:{file}')
            with open(file, "w") as f:
                f.write(json_dumps({"label":new_label,"path":path_to_scan_from_entry,"dev":check_dev,"compression":compression_level,"max_subprocesses":max_subprocesses,"cde":cde_list,"hidden":include_hidden,"exclude":exclude}))
                #f.write(json_dumps([new_label,path_to_scan_from_entry,check_dev,compression_level,max_subprocesses,cde_list,include_hidden,exclude]))

        except Exception as e:
            print(e)
        else:
            creation_thread=Thread(target=lambda : librer_core.create_new_record(self.temp_dir,self.single_record_show_schedule,new_label,group),daemon=True)
            creation_thread.start()

            creation_thread_is_alive = creation_thread.is_alive

            #############################

            self_progress_dialog_on_scan_progr1var_set = self.progress_dialog_on_scan.progr1var.set
            self_progress_dialog_on_scan_progr2var_set = self.progress_dialog_on_scan.progr2var.set
            self_progress_dialog_on_scan_progr3var_set = self.progress_dialog_on_scan.progr3var.set

            self_progress_dialog_on_scan_lab_r1_config = self.progress_dialog_on_scan.lab_r1.config
            self_progress_dialog_on_scan_lab_r2_config = self.progress_dialog_on_scan.lab_r2.config
            self_progress_dialog_on_scan_lab_r3_config = self.progress_dialog_on_scan.lab_r3.config

            update_once=True

            prev_curr_files = curr_files = 0

            wait_var=BooleanVar()
            wait_var_set = wait_var.set
            wait_var_get = wait_var.get
            wait_var_set(False)

            self_main_after = self.main.after
            self_main_wait_variable = self.main.wait_variable

            self_get_hg_ico = self.get_hg_ico

            def update_compression_progress_labels(message):
                formatted_message=self.format_progress_message(message)
                message_lines=formatted_message.splitlines()
                stage_name=message_lines[0] if message_lines else ''
                numbers=''
                percentage=''
                if len(message_lines)>1:
                    progress_line=message_lines[1]
                    numbers,percent_separator,percent_value=progress_line.rpartition(' (')
                    if percent_separator and percent_value.endswith(')'):
                        percentage=percent_value[:-1]
                    else:
                        numbers=progress_line

                self_progress_dialog_on_scan_update_lab_text(0,stage_name)
                self_progress_dialog_on_scan_update_lab_text(1,numbers)
                self_progress_dialog_on_scan_update_lab_text(3,'')
                self_progress_dialog_on_scan_update_lab_text(4,'')
                try:
                    compression_percent=float(percentage.rstrip('%')) if percentage else 0
                except ValueError:
                    compression_percent=0
                compression_percent=max(0,min(100,compression_percent))
                self_progress_dialog_on_scan_progr3var_set(compression_percent)
                self_progress_dialog_on_scan_lab_r3_config(text=f'{compression_percent:.2f}%' if percentage else '')
                return formatted_message

            self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('If you abort at this stage,\nData record will not be created.')
            self_configure_tooltip(str_self_progress_dialog_on_scan_abort_button)

            time_to_show_busy_sign=0

            switch_done=False

            prev_stage=-1
            while creation_thread_is_alive():
                try:
                    now=time()
                    ######################################################################################

                    if self.action_abort:
                        librer_core.abort()
                        self.action_abort=False
                    elif self.action_abort_single:
                        librer_core.abort_single()
                        self.action_abort_single=False

                    if prev_stage!=librer_core.stage:
                        if prev_stage==1 and librer_core.stdout_cde_complete:
                            self_progress_dialog_on_scan_progr1var_set(100)
                            self_progress_dialog_on_scan_progr2var_set(100)
                        self_progress_dialog_on_scan_update_lab_text(0,'')
                        self_progress_dialog_on_scan_update_lab_text(1,'')
                        self_progress_dialog_on_scan_update_lab_image(2,self_ico_empty)
                        self_progress_dialog_on_scan_update_lab_text(3,'')
                        self_progress_dialog_on_scan_update_lab_text(4,'')
                        prev_stage=librer_core.stage
                        switch_done=False
                        stage_status={
                            0:'Creating new data record (scanning)',
                            1:'Creating new data record (Custom Data Extraction)',
                            2:'Creating new data record (packing)',
                            3:'Saving record...',
                            4:'Creating new data record (compression)',
                            5:'Record creation finished.',
                        }.get(librer_core.stage)
                        if stage_status:
                            self.status(STR(stage_status),do_log=False)

                    if librer_core.stage==0: #scan stage
                        if not switch_done:
                            self_progress_dialog_on_scan.widget.title(STR('Creating new data record (scanning)'))
                            self_progress_dialog_on_scan.abort_single_button.pack_forget()
                            switch_done=True

                        change3 = self_progress_dialog_on_scan_update_lab_text(3,local_bytes_to_str(librer_core.stdout_sum_size) )
                        change4 = self_progress_dialog_on_scan_update_lab_text(4,'%s files' % fnumber(librer_core.stdout_quant_files) )
                    elif librer_core.stage==1: #cde stage
                        if not switch_done:
                            self_progress_dialog_on_scan.widget.title(STR('Creating new data record (Custom Data Extraction)'))
                            self_progress_dialog_on_scan.abort_single_button.pack(side='left', anchor='center',padx=5,pady=5)

                            if max_subprocesses==1:
                                self_progress_dialog_on_scan.abort_single_button.configure(image=self.ico_abort,text=STR('Abort single file'),compound='left',width=15,command=self.abort_single,state='normal')
                            else:
                                self_progress_dialog_on_scan.abort_single_button.configure(image=self.ico_abort,text=STR('Abort single file'),compound='left',width=15,state='disabled')

                            self_progress_dialog_on_scan.abort_button.configure(image=self.ico_abort,text=STR('Abort'),compound='left',width=15,state='normal')

                            self_tooltip_message[str_self_progress_dialog_on_scan_abort_button]=STR('If you abort at this stage,\nCustom Data will be incomplete.')
                            self_tooltip_message[str_self_progress_dialog_on_scan_abort_single_button]=STR('ABORT_PROGRESS_TOOLTIP')
                            switch_done=True

                        change3 = self_progress_dialog_on_scan_update_lab_text(3,STR('Extracted Custom Data: ') + local_bytes_to_str(librer_core.stdout_cde_size_extracted) )
                        change4 = self_progress_dialog_on_scan_update_lab_text(4,STR('Extraction Errors : ') + fnumber(librer_core.stdout_cde_errors_quant_all) )

                        files_q = librer_core.stdout_files_cde_quant

                        files_size = librer_core.stdout_files_cde_size
                        files_size_perc = 100 if librer_core.stdout_cde_complete else files_size * 100.0 / librer_core.stdout_files_cde_size_sum if librer_core.stdout_files_cde_size_sum else 0

                        self_progress_dialog_on_scan_progr1var_set(files_size_perc)
                        files_q_perc=100 if librer_core.stdout_cde_complete else files_q * 100.0 / librer_core.stdout_files_cde_quant_sum if librer_core.stdout_files_cde_quant_sum else 0
                        self_progress_dialog_on_scan_progr2var_set(files_q_perc)

                        self_progress_dialog_on_scan_lab_r1_config(text=f'{local_bytes_to_str(librer_core.stdout_files_cde_size)} / {local_bytes_to_str(librer_core.stdout_files_cde_size_sum)}')
                        self_progress_dialog_on_scan_lab_r2_config(text=f'{fnumber(files_q)} / {fnumber(librer_core.stdout_files_cde_quant_sum)}')

                    elif librer_core.stage==2: #packing stage
                        if not switch_done:
                            self_progress_dialog_on_scan.widget.title(STR('Creating new data record (packing)'))
                            switch_done=True
                        change3 = False
                        change4 = False
                        self_progress_dialog_on_scan.abort_button.configure(state='normal')
                        self_progress_dialog_on_scan.abort_single_button.configure(state='disabled')
                        info_line=self.format_progress_message(librer_core.stdout_info_line_current)
                        change0=self_progress_dialog_on_scan_update_lab_text(0,info_line)

                    elif librer_core.stage==3: #save stage
                        if not switch_done:
                            self_progress_dialog_on_scan.widget.title(STR('Saving record...'))
                            switch_done=True
                        change3 = False
                        change4 = False
                        self_progress_dialog_on_scan.abort_button.configure(state='disabled')
                        self_progress_dialog_on_scan.abort_single_button.configure(state='disabled')
                        change0=self_progress_dialog_on_scan_update_lab_text(0,STR('Saving record...'))

                    elif librer_core.stage==4: #compression stage
                        if not switch_done:
                            self_progress_dialog_on_scan.widget.title(STR('Creating new data record (compression)'))
                            switch_done=True
                        change3 = False
                        change4 = False
                        self_progress_dialog_on_scan.abort_button.configure(state='disabled')
                        self_progress_dialog_on_scan.abort_single_button.configure(state='disabled')
                        info_line=update_compression_progress_labels(librer_core.stdout_info_line_current)
                        change0=False
                        self.status(
                            f'{STR("Creating new data record (compression)")} — {info_line.replace(chr(10)," | ")}',
                            do_log=False,
                        )

                    else:
                        change3 = False
                        change4 = False

                        self_progress_dialog_on_scan.abort_button.configure(state='disabled')
                        self_progress_dialog_on_scan.abort_single_button.configure(state='disabled')

                        if len(librer_core.stdout_info_line_current)>50:
                            change0 = self_progress_dialog_on_scan_update_lab_text(0,f'...{librer_core.stdout_info_line_current[-50:]}')
                        else:
                            change0 = self_progress_dialog_on_scan_update_lab_text(0,librer_core.stdout_info_line_current)

                    ###############################################
                    if change3 or change4:
                        time_to_show_busy_sign=now+1.0

                        if update_once:
                            update_once=False
                            self_progress_dialog_on_scan_update_lab_image(2,self_ico_empty)
                            self_progress_dialog_on_scan_update_lab_text(0,'')
                    else :
                        if now>time_to_show_busy_sign:
                            if librer_core.stage in (2,4):
                                if librer_core.stage==4:
                                    update_compression_progress_labels(librer_core.stdout_info_line_current)
                                else:
                                    change0=self_progress_dialog_on_scan_update_lab_text(0,info_line)
                            elif librer_core.stage==3:
                                change0=self_progress_dialog_on_scan_update_lab_text(0,STR('Saving record...'))
                            elif len(librer_core.stdout_info_line_current)>50:
                                change0 = self_progress_dialog_on_scan_update_lab_text(0,f'...{librer_core.stdout_info_line_current[-50:]}')
                            else:
                                change0 = self_progress_dialog_on_scan_update_lab_text(0,librer_core.stdout_info_line_current)

                            self_progress_dialog_on_scan_update_lab_image(2,self_get_hg_ico())
                            update_once=True
                    ###############################################

                except Exception as e:
                    print(e)
                    l_error(e)
                    change0 = self_progress_dialog_on_scan_update_lab_text(0,str(e))

                self_main_after(25,lambda : wait_var_set(not wait_var_get()))
                self_main_wait_variable(wait_var)

                ######################################################################################

            creation_thread.join()

        self_progress_dialog_on_scan.hide(True)

        #################################################################################################################################################

        self.cfg.set(CFG_KEY_SINGLE_DEVICE,check_dev)
        self.cfg.write()

        self_progress_dialog_on_scan_update_lab_text(1,'')
        self_progress_dialog_on_scan_update_lab_image(2,self_ico_empty)
        self_progress_dialog_on_scan_update_lab_text(3,'')
        self_progress_dialog_on_scan_update_lab_text(4,'')

        self_progress_dialog_on_scan.abort_single_button.configure(state='disabled')
        self_progress_dialog_on_scan.abort_button.configure(state='disabled')

        self_progress_dialog_on_scan_update_lab_image(2,self_ico_empty)
        ##################################

        self.clear_search_results()

        return True
    def resolve_duplicate_scan_records(self,old_records,new_record):
        dialog=self.get_simple_question_dialog()
        old_records=sorted(old_records,key=lambda record:record.header.label.casefold())
        max_listed_records=10
        record_names=[record.header.label for record in old_records[:max_listed_records]]
        if len(old_records)>max_listed_records:
            record_names.append(STR('More records omitted from this list'))

        message=(
            STR('Existing records with the same scanned path:') + f' {len(old_records)}\n\n'
            + '\n'.join('• ' + name for name in record_names)
            + '\n\n' + STR('New record:') + ' ' + new_record.header.label
            + '\n\n' + STR('Replace all matching old records with this new record? This operation cannot be undone.')
        )

        if not hasattr(self,'duplicate_scan_global_option_var'):
            self.duplicate_scan_global_option_var=BooleanVar()
            self.duplicate_scan_global_option_cb=Checkbutton(
                dialog.area_main,
                text=STR('Turn off this prompt globally in Settings'),
                variable=self.duplicate_scan_global_option_var,
            )
            self.duplicate_scan_global_option_cb.grid(row=1,column=0,sticky='w',padx=5,pady=4)

        option_cb=self.duplicate_scan_global_option_cb
        option_var=self.duplicate_scan_global_option_var
        option_cb.configure(text=STR('Turn off this prompt globally in Settings'))
        option_var.set(False)
        option_cb.grid()
        dialog.duplicate_prompt_decision=False
        remember_geometry=dialog.remember_geometry

        def keep_existing_records():
            dialog.res_bool=False
            dialog.duplicate_prompt_decision=True
            dialog.hide(True)

        dialog.label.configure(wraplength=760)
        dialog.ok_button.configure(text=STR('Replace all'))
        dialog.cancel_button.configure(text=STR('Keep all'),command=keep_existing_records)
        try:
            dialog.remember_geometry=False
            dialog.show(STR('Replace records with the same scanned path?'),message)
            replace_old_records=dialog.res_bool
            decision_made=dialog.res_bool or dialog.duplicate_prompt_decision
            disable_future_prompt=option_var.get() if decision_made else False
        finally:
            dialog.remember_geometry=remember_geometry
            option_cb.grid_remove()
            dialog.label.configure(wraplength=0)
            dialog.ok_button.configure(text='OK')
            dialog.cancel_button.configure(text=STR('Cancel'),command=dialog.hide)

        if disable_future_prompt:
            self.cfg.set(CFG_KEY_check_duplicate_path,False)
            if hasattr(self,'check_duplicate_path_var'):
                self.check_duplicate_path_var.set(False)
            self.cfg.write()

        if replace_old_records:
            for record in old_records:
                self.remove_record(record,new_record,confirmed=True)
    def remove_record(self,record_to_delete,new_record_par=None,confirmed=False):
        if not confirmed:
            dialog=self.get_simple_question_dialog()
            title=STR('Delete old data record with the same scanned path ?') if new_record_par else STR('Delete selected data record ?')

            record_2delete_info=("Old record:\n\n" if new_record_par else "") + librer_core.record_info_alias_wrapper(record_to_delete,record_to_delete.txtinfo_medium)
            new_record_info="\n\nNew record:\n\n" + librer_core.record_info_alias_wrapper(new_record_par,new_record_par.txtinfo_medium) if new_record_par else ""

            message=record_2delete_info + new_record_info
            if new_record_par:
                message += "\n\n" + "Custom Data and filestrucure in the old record may be different !"
            message += "\n\n" + "This operation cannot be undone !"

            dialog.show(title,message)
            if not dialog.res_bool:
                self.update_records_stats()
                return False

        record_item=self.record_to_item[record_to_delete]
        tree=self.tree
        previous_visible_items=[
            item for item in self.get_visible_items()
            if item
        ]
        tree.delete(record_item)

        group=librer_core.get_record_group(record_to_delete)
        size=record_to_delete.header.scanned_size

        del self.record_to_item[record_to_delete]
        del self.item_to_record[record_item]
        self.item_to_data_index.pop(record_item,None)
        self.purify_items_cache()

        res=librer_core.delete_record(record_to_delete)
        l_info(f'deleted file:{res}')

        if group:
            self.group_to_size_sum[group]-=size
            self.single_group_update_size(group)

        self.clear_search_results()
        self.status_record.configure(image=self.ico_empty,text='---',compound='left')

        replacement_item=(
            self.record_to_item.get(new_record_par)
            if new_record_par else None
        )
        if replacement_item and tree.exists(replacement_item):
            self.focus_tree_item(replacement_item)
        else:
            self.focus_nearest_tree_item(record_item,previous_visible_items)
        self.update_records_stats()
        return True
    def delete_action(self):
        if not self.block_processing_stack:
            item = self.sel_item

            is_group = bool(self.tree.tag_has(self.GROUP,item))
            is_record = bool(self.tree.tag_has(self.RECORD_RAW,item) or self.tree.tag_has(self.RECORD,item))

            if self.current_record and is_record:
                self.remove_record(self.current_record)

            elif self.current_group and is_group:
                self.remove_group()
    def set_scan_label_entry_values(self):
        path_to_scan_from_entry = str(abspath(self.path_to_scan_entry_var.get()))

        self.scan_label_entry_values_set=set()
        for record_temp in self.scan_path_2_records.get(path_to_scan_from_entry,[]):
            self.scan_label_entry_values_set.add(record_temp.header.label)
            self.scan_label_entry_var.set(record_temp.header.label)

        self.scan_label_entry.configure(values=sorted(self.scan_label_entry_values_set))
    def scan_dialog_show(self):
        dialog = self.get_scan_dialog()
        default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
        self.scan_compr_var.set(default_compression)
        self.scan_compr_var_int.set(default_compression)
        default_max_subprocesses=self.cfg.get(CFG_KEY_MAX_SUBPROCESSES)
        self.scan_max_subprocesses_var.set(default_max_subprocesses)
        self.scan_max_subprocesses_var_int.set(default_max_subprocesses)

        group=self.get_selected_tree_group()

        if group:
            dialog.widget.title(STR('Create new data record in group:') + f'{group}' )
            self.scan_dialog_group = group
        else:
            dialog.widget.title( STR('Create new data record') )
            self.scan_dialog_group = None

        self.status(STR("Opening dialog ..."))
        e=0
        sklejka_settings = self.cfg.get(CFG_KEY_CDE_SETTINGS)

        do_clear_settings = False
        if sklejka_settings:
            for e_section in sklejka_settings:
                try:
                    v1,v2,v3,v4,v5,v6,v7,v8,v9 = e_section

                    self.CDE_use_var_list[e].set(bool(v1=='1'))
                    self.CDE_mask_var_list[e].set(v2)
                    self.CDE_size_min_var_list[e].set(v3)
                    self.CDE_size_max_var_list[e].set(v4)
                    self.CDE_executable_var_list[e].set(v5)
                    self.CDE_parameters_var_list[e].set(v6)
                    self.CDE_shell_var_list[e].set(bool(v7=='1'))
                    self.CDE_timeout_var_list[e].set(v8)
                    self.CDE_crc_var_list[e].set(bool(v9=='1'))
                    e+=1
                except Exception as exc:
                    print(exc,e,e_section)
                    do_clear_settings=True

                    break
        else:
            do_clear_settings=True

        if do_clear_settings:
            for e in range(self.CDE_ENTRIES_MAX):
                self.CDE_use_var_list[e].set(False)
                self.CDE_mask_var_list[e].set('')
                self.CDE_size_min_var_list[e].set('')
                self.CDE_size_max_var_list[e].set('')
                self.CDE_executable_var_list[e].set('')
                self.CDE_parameters_var_list[e].set('')
                self.CDE_shell_var_list[e].set(False)
                self.CDE_timeout_var_list[e].set('')
                self.CDE_crc_var_list[e].set(False)

            if sklejka_settings:
                self.cfg.set(CFG_KEY_CDE_SETTINGS,[])
                self.cfg.write()

        for e in range(self.CDE_ENTRIES_MAX):
            self.use_checkbutton_mod(e,False)

        self.configure_scan_button()

        dialog.do_command_after_show=lambda : self.status("")

        if not self.path_is_dropped:
            prop_scan_path=self.current_record.header.scan_path if self.current_record else None
            prop_label=self.current_record.header.label if self.current_record else None

            self.path_to_scan_entry_var.set(prop_scan_path)
            self.scan_label_entry_var.set(prop_label)
            self.set_scan_label_entry_values()

        dialog.show(defer_updates=True)
    def set_dev_to_scan_menu(self):
        self.drives_menu.delete(0,'end')

        if not windows:
            try:
                labes_dict = get_dev_labes_dict()
            except Exception as lsblk_ex:
                print(lsblk_ex)

        l_info("scanning_for_partitions")
        for part in disk_partitions(all=False):
            filesystem_label=None
            l_info(f"{part=},{part.opts=},{part.fstype=},{part.mountpoint}")

            if windows:
                if not part.fstype:
                    # skip cd-rom drives with no disk in it; they may raise
                    # ENOENT, pop-up a Windows GUI error for a non-ready
                    # partition or just hang.
                    continue

                try:
                    filesystem_label = GetVolumeInformation(part.mountpoint)[0]
                except Exception as lab_ex:
                    print(lab_ex)
            else:
                try:
                    filesystem_label = labes_dict[part.mountpoint]
                except Exception as lab_ex:
                    print(lab_ex)

            if part.fstype != 'squashfs':
                self.drives_menu.add_command(label=f'{part.mountpoint} ({filesystem_label})' if filesystem_label else part.mountpoint,command = lambda dev=part.mountpoint,label=filesystem_label : self.set_dev_to_scan(dev,label) )
    def set_dev_to_scan(self,dev,label=None):
        self.path_to_scan_entry_var.set(dev)
        new_val=label if label else dev
        self.scan_label_entry_var.set(new_val)

        self.set_scan_label_entry_values()

        self.scan_label_entry.selection_range(0, 'end')
    def set_path_to_scan(self):
        initialdir = self.last_dir if self.last_dir else self.cwd
        if res:=askdirectory(title=STR('Select Directory'),initialdir=initialdir,parent=self.scan_dialog.area_main):
            self.last_dir = res
            self.path_to_scan_entry_var.set(normpath(abspath(res)))
            self.scan_label_entry.focus_set()
            new_val=platform_node() + ':' + str(abspath(self.path_to_scan_entry_var.get()))
            self.scan_label_entry_var.set(new_val)

            self.scan_label_entry_values_set={new_val}
            self.scan_label_entry.configure(values=sorted(self.scan_label_entry_values_set))
            self.scan_label_entry.selection_range(0, 'end')
    def threaded_simple_run(self,command_list,shell):
        l_info(f'threaded_simple_run {command_list=}')
        output_list_append = self.output_list.append

        try:
            self.subprocess = uni_popen(command_list,shell)
        except Exception as re:
            print('test run error',re,flush = True)
            output_list_append(str(re))
        else:
            subprocess_stdout_readline = self.subprocess.stdout.readline
            subprocess_poll = self.subprocess.poll
            while True:
                try:
                    line = subprocess_stdout_readline()
                except Exception as le:
                    #print(command_list,le,flush = True)
                    line = f'{le}'
                    self.test_decoding_error = True

                self.info_line = line
                output_list_append(line.rstrip('\n\r'))

                if not line and subprocess_poll() is not None:
                    self.returncode[0]=self.subprocess.returncode
                    break

        self.subprocess = True
        sys.exit(0) #thread
    def abort_single(self):
        self.status(STR("Abort single pressed ..."))
        l_info("Abort single pressed ...")
        self.action_abort_single=True
    def kill_test(self):
        if self.subprocess and self.subprocess!=True:
            kill_subprocess(self.subprocess)
    def cde_test(self,e):
        initialdir = self.last_dir if self.last_dir else self.cwd
        if full_file_path:=askopenfilename(title=STR('Select File'),initialdir=initialdir,parent=self.scan_dialog.area_main,filetypes=( (STR("All Files"),"*.*"),(STR("All Files"),"*") ) ):
            self.last_dir=dirname(full_file_path)

            executable = self.CDE_executable_var_list[e].get()
            parameters = self.CDE_parameters_var_list[e].get()
            shell = self.CDE_shell_var_list[e].get()
            timeout = self.CDE_timeout_var_list[e].get()

            try:
                timeout_int = int(timeout)
            except:
                timeout_int = None

            command,command_info = get_command(executable,parameters,normpath(full_file_path),shell)

            info = command_info + '\n' + ( ('\ntimeout:' + str(timeout_int)) if timeout_int else '') + f'\nshell:{"Yes" if shell else "No"}'

            ask_dialog = self.get_text_ask_dialog_on_scan()
            simple_progress_dialog_scan = self.get_simple_progress_dialog_on_scan()

            ask_dialog.show(STR('Test Custom Data Extractor on selected file ?'),info)
            self.store_text_dialog_fields(ask_dialog)

            wait_var=BooleanVar()
            wait_var.set(False)

            self_main_after = self.main.after
            self_main_wait_variable = self.main.wait_variable
            wait_var_set = wait_var.set
            wait_var_get = wait_var.get

            self.cfg.write()

            if ask_dialog.res_bool:
                self.returncode=[100]
                self.output_list = []

                self.action_abort=False
                crc = False

                self.test_decoding_error = False

                self.subprocess = None

                test_thread = Thread(target = lambda: self.threaded_simple_run(command,shell),daemon=True)

                simple_progress_dialog_scan.command_on_close=self.kill_test

                self.info_line=''
                simple_progress_dialog_scan_update_lab_text = simple_progress_dialog_scan.update_lab_text
                simple_progress_dialog_scan_update_lab_image = simple_progress_dialog_scan.update_lab_image
                simple_progress_dialog_scan_update_lab_text(0,'')
                simple_progress_dialog_scan_update_lab_text(1,'')
                simple_progress_dialog_scan.show(STR('Testing selected Custom Data Extractor'))

                test_thread.start()

                timeout_val=time()+float(timeout_int) if timeout_int else None

                while test_thread.is_alive():
                    simple_progress_dialog_scan_update_lab_image(2,self.get_hg_ico())

                    if timeout_val :
                        time_left = timeout_val-time()
                        if time_left>0:
                            simple_progress_dialog_scan_update_lab_text(0,f'timeout: {int(time_left)}')
                        else:
                            simple_progress_dialog_scan_update_lab_text(0,'')
                            self.output_list.append(f'Timeout {timeout_int}s.')
                            self.kill_test()

                    simple_progress_dialog_scan_update_lab_text(1,f'...{self.info_line[-50:]}')

                    self_main_after(25,lambda : wait_var_set(not wait_var_get()))
                    self_main_wait_variable(wait_var)

                test_thread.join()

                simple_progress_dialog_scan.hide(True)

                output = '\n'.join(self.output_list).strip()

                self.get_text_dialog_on_scan().show(STR('CDE Test finished') + f' {"OK" if self.returncode[0]==0 and not self.test_decoding_error else STR("with Error")}',output)
                self.store_text_dialog_fields(self.text_dialog_on_scan)
    def cde_up(self,e):
        e_up=e-1

        for n_list in [self.CDE_use_var_list,self.CDE_mask_var_list,self.CDE_size_min_var_list,self.CDE_size_max_var_list,self.CDE_executable_var_list,self.CDE_parameters_var_list,self.CDE_shell_var_list,self.CDE_timeout_var_list]:
            ve = n_list[e].get()
            v_e_up = n_list[e_up].get()

            n_list[e].set(v_e_up)
            n_list[e_up].set(ve)

            self.use_checkbutton_mod(e)
            self.use_checkbutton_mod(e_up)
    def cde_entry_open(self,e) :
        initialdir = self.last_dir if self.last_dir else self.cwd
        if res:=askopenfilename(title=STR('Select File'),initialdir=initialdir,parent=self.scan_dialog.area_main,filetypes=((STR("Executable Files"),"*.exe"),(STR("Bat Files"),"*.bat"),(STR("All Files"),"*")) if windows else ((STR("Bash Files"),"*.sh"),(STR("All Files"),"*")) ):
            self.last_dir=dirname(res)

            expr = normpath(abspath(res))
            self.CDE_executable_var_list[e].set(expr)
    @restore_status_line
    @block
    def access_filestructure(self,record):
        self.hide_tooltip()
        self.popup_unpost()
        self.status(STR('loading filestructure ...'))
        self.main.update_idletasks()
        if record.decompressed_filestructure:
            return True
        return record.decompress_filestructure()
    @restore_status_line
    @block
    def access_customdata(self,record):
        self.hide_tooltip()
        self.popup_unpost()
        self.status(STR('loading Custom Data ...'))
        self.main.update()
        record.decompress_filestructure()
        record.decompress_customdata()

        item = self.record_to_item[record]
        self.tree.item(item,image=self.get_record_raw_icon(record))
    def set_search_result_record_index(self):
        if self.current_record:
            new_index=librer_core.records_sorted.index(self.current_record)
            self.search_result_record_index = new_index
            record_results = [
                result for record, result in self.get_search_results_in_tree_order()
                if record is self.current_record
            ]
            if record_results:
                first_result = record_results[0]
                self.search_result_index = self.current_record.search_results.index(first_result)
                self.search_result_navigation_current = (self.current_record, str(first_result[3]))
            else:
                self.search_result_index = 0
                self.search_result_navigation_current = None
    def set_search_result_indexes(self,subpath_list=None):
        if subpath_list:
            path_tuple = tuple(subpath_list)
            for record, result in self.get_search_results_in_tree_order():
                if record is self.current_record and result[0] == path_tuple:
                    self.search_result_index = record.search_results.index(result)
                    self.search_result_navigation_current = (record, str(result[3]))
                    break
    @restore_status_line
    def locate_found_item(self,item):
        self.status(STR('Locating search result...'),do_log=False)
        result_data=self.found_item_to_data.get(item)
        if result_data is None:
            return False
        record,path_tuple,_index = result_data

        record_item = self.record_to_item[record]

        current_item = record_item

        self_open_item = self.open_item

        self_open_item(current_item)

        self_get_child_of_name = self.get_child_of_name

        for item_name in path_tuple:
            child_item = self_get_child_of_name(record,current_item,item_name)

            if child_item:
                current_item = child_item
                self_open_item(current_item)
                self.tree.update_idletasks()
            else:
                self.info_dialog_on_main.show('cannot find item:',item_name)
                return False

        self.sel_item = current_item
        self.tree_item_focused(current_item,can_move=False)

        tree=self.tree
        parent=tree.parent(current_item)
        while parent:
            tree.item(parent,open=True)
            parent=tree.parent(parent)

        tree.selection_set(current_item)
        self.tree_focus(current_item)
        self.visible_items_uptodate=False
        tree.see(current_item)
        tree.update_idletasks()
        self.visible_items_update()
        return True
    def close_item(self,item=None):
        self.visible_items_uptodate=False
    def open_item_with_update(self,item=None):
        self.open_item(item)
        self.visible_items_update()
        if not item:
            item=self.tree.focus()

        self.wrapped_see(item, True)
    def _customdata_item_size(self,record,cd_index):
        sizes=getattr(record,'_customdata_item_sizes',None)
        if not isinstance(sizes,dict):
            sizes={}
            record._customdata_item_sizes=sizes
        if type(cd_index) is not int or cd_index<0:
            l_error(f'invalid Custom Data index for size calculation: {cd_index!r}')
            return -1
        if cd_index in sizes:
            return sizes[cd_index]
        return None
    def _ensure_customdata_item_size_worker(self):
        if not hasattr(self,'customdata_item_size_requests'):
            self.customdata_item_size_requests=Queue()
            self.customdata_item_size_results=Queue()
            self.customdata_item_size_pending=set()
            self.customdata_item_size_poll_after=None
            self.customdata_item_size_worker_started=False
        if not self.customdata_item_size_worker_started:
            self.customdata_item_size_worker_started=True
            Thread(target=self._customdata_item_size_worker,daemon=True).start()
    def _customdata_item_size_worker(self):
        while True:
            request=self.customdata_item_size_requests.get()
            result={
                'key':request['key'],
                'record':request['record'],
                'indices':request['indices'],
                'sizes':{},
                'error':None,
            }
            preview_record=None
            try:
                record_path=request['record_path']
                record_mtime_ns=request['record_mtime_ns']
                if os_stat(record_path).st_mtime_ns!=record_mtime_ns:
                    raise RuntimeError('Record changed before Custom Data size calculation.')

                preview_record=request['record_class']()
                if load_error:=preview_record.load(record_path):
                    raise RuntimeError(str(load_error))
                if not preview_record.decompress_customdata():
                    raise RuntimeError('Cannot load the record Custom Data.')

                for cd_index in request['indices']:
                    if type(cd_index) is not int or cd_index<0 or cd_index>=len(preview_record.customdata):
                        raise ValueError(f'invalid Custom Data index: {cd_index!r}')
                    item=preview_record.customdata[cd_index]
                    if not isinstance(item,(tuple,list)) or len(item)<3:
                        raise ValueError(f'invalid Custom Data entry at index {cd_index}.')
                    result['sizes'][cd_index]=asizeof(item)

                if os_stat(record_path).st_mtime_ns!=record_mtime_ns:
                    raise RuntimeError('Record changed during Custom Data size calculation.')
            except Exception as exc:
                result['error']=str(exc)
            finally:
                if preview_record is not None and preview_record.decompressed_customdata:
                    try:
                        preview_record.unload_customdata()
                    except Exception as exc:
                        result['error']=result['error'] or (
                            f'cannot unload Custom Data size worker record: {exc}'
                        )
                item=None
                preview_record=None

            self.customdata_item_size_results.put(result)
    def _request_customdata_item_sizes(self,record,indices):
        if not indices:
            return
        self._ensure_customdata_item_size_worker()
        all_indices=set(record.cd_indexes.values())
        sizes=getattr(record,'_customdata_item_sizes',{})
        if not isinstance(sizes,dict):
            sizes={}
            record._customdata_item_sizes=sizes
        indices=all_indices.difference(sizes)
        if not indices:
            return
        try:
            record_mtime_ns=os_stat(record.file_path).st_mtime_ns
        except OSError as exc:
            l_error(f'cannot stat record for Custom Data size calculation: {exc}')
            sizes.update({cd_index:-1 for cd_index in indices})
            self._update_customdata_item_size_cells(record)
            return

        key=(record.file_path,record_mtime_ns)
        if key in self.customdata_item_size_pending:
            return
        self.customdata_item_size_pending.add(key)
        self.customdata_item_size_requests.put({
            'key':key,
            'record':record,
            'record_class':record.__class__,
            'record_path':record.file_path,
            'record_mtime_ns':record_mtime_ns,
            'indices':tuple(sorted(indices)),
        })
        if self.customdata_item_size_poll_after is None:
            self.customdata_item_size_poll_after=self.main.after(
                40,
                self._poll_customdata_item_size_results,
            )
    def _poll_customdata_item_size_results(self):
        self.customdata_item_size_poll_after=None
        while True:
            try:
                result=self.customdata_item_size_results.get_nowait()
            except Empty:
                break
            self.customdata_item_size_pending.discard(result['key'])
            record=result['record']
            if not record.decompressed_filestructure:
                continue
            sizes=getattr(record,'_customdata_item_sizes',None)
            if not isinstance(sizes,dict):
                sizes={}
                record._customdata_item_sizes=sizes
            if result['error']:
                l_error(f'cannot calculate Custom Data entry sizes: {result["error"]}')
                sizes.update({cd_index:-1 for cd_index in result['indices']})
            else:
                sizes.update(result['sizes'])
            self._update_customdata_item_size_cells(record)

        if self.customdata_item_size_pending:
            self.customdata_item_size_poll_after=self.main.after(
                40,
                self._poll_customdata_item_size_results,
            )
    def _update_customdata_item_size_cells(self,record):
        tree=self.tree
        sizes=getattr(record,'_customdata_item_sizes',{})
        parents=set()
        for item,data_index in tuple(self.item_to_data_index.items()):
            if data_index is None or not tree.exists(item):
                continue
            try:
                record_item,_record_name,_subpath_list=self.get_item_record(item)
                if self.item_to_record.get(record_item) is not record:
                    continue
                cd_index=record.cd_indexes.get(data_index)
                if cd_index not in sizes:
                    continue
                values=list(tree.item(item,'values'))
                size=sizes[cd_index]
                values[14]=size
                values[15]=bytes_to_str(size) if size>=0 else '-'
                tree.item(item,values=tuple(values))
                parents.add(tree.parent(item))
            except TclError:
                continue

        colname=self.column_sort_last_params[0]
        if self.REAL_SORT_COLUMN.get(colname)=='cd_size':
            for parent in parents:
                self.tree_sort_item(parent)
    @restore_status_line
    @block
    def open_item(self,item=None):
        tree=self.tree

        if not item:
            item=tree.focus()

        #print('open_item[1]:',item)
        if tree.tag_has(self.GROUP,item):
            pass
        else:
            children=tree.get_children(item)
            opened = tree.set(item,'opened')
            LUT_decode_loc = LUT_decode
            if opened=='0' and children:
                self.status(STR('Loading folder contents...'),do_log=False)
                colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params
                sort_index_local=sort_index

                def numeric_sort_value(value):
                    try:
                        return int(value)
                    except (TypeError,ValueError):
                        return 0

                sort_val_func = numeric_sort_value if is_numeric else lambda x : x

                self_FILE = self.FILE
                self_DIR = self.DIR
                self_SYMLINK = self.SYMLINK
                local_bytes_to_str = bytes_to_str

                new_items_values = []

                ###############################################
                record_item,record_name,subpath_list = self.get_item_record(item)

                record = self.item_to_record[record_item]

                self_item_to_data_index = self.item_to_data_index

                if tree.tag_has(self.RECORD_RAW,item):
                    if not self.access_filestructure(record):
                        return False

                    self_item_to_data_index[item] = 0
                    tree.delete(*children)

                    #"fs_names","fs_codes","fs_sizes","fs_times","cd_indexes","fs_parents"

                    self.tree.item(item,tags=self.RECORD, image=self.get_record_raw_icon(record))
                    self.tree_on_select(can_move=False)
                elif not record.decompressed_filestructure:
                    if not self.access_filestructure(record):
                        return False
                    tree.delete(*children)
                else:
                    tree.delete(*children)

                this_item_index=self_item_to_data_index[item]

                top_entry_name,top_code,top_size,top_mtime = record.fs_names[this_item_index],record.fs_codes[this_item_index],record.fs_sizes[this_item_index],record.fs_times[this_item_index],

                top_is_dir,top_is_file,top_is_symlink,top_is_bind,top_has_cd,top_has_files,top_cd_ok,top_cd_aborted,top_cd_empty,top_aux2 = LUT_decode_loc[top_code]

                self_ico_folder_error = self.ico_folder_error
                self_ico_folder_link = self.ico_folder_link
                self_ico_folder = self.ico_folder
                self_ico_cd_ok = self.ico_cd_ok
                self_ico_cd_error = self.ico_cd_error

                self_cd_ico_aborted = self.ico_cd_aborted
                self_cd_ico_empty = self.ico_cd_empty

                self_ico_empty = self.ico_empty

                search_results_indexes = [search_result[3] for search_result in record.search_results]

                self_FOUND = self.FOUND

                if top_has_files:
                    data_index=self_item_to_data_index[item]
                    customdata_indices_to_size=set()

                    record_fs_names = record.fs_names
                    record_fs_codes = record.fs_codes
                    record_fs_sizes = record.fs_sizes
                    record_fs_times = record.fs_times

                    for child_index in record.fs_children[data_index]:
                        entry_name = record_fs_names[child_index]
                        code = record_fs_codes[child_index]
                        size = record_fs_sizes[child_index]
                        mtime = record_fs_times[child_index]

                        is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode_loc[code]

                        kind = self_DIR if is_dir else self_FILE

                        image = (self_ico_folder_error if size==-1 else self_ico_folder_link if is_symlink or is_bind else self_ico_folder) if is_dir else (self_ico_cd_ok if cd_ok else self_cd_ico_aborted if cd_aborted else self_cd_ico_empty if cd_empty else self_ico_cd_error) if has_cd else self_ico_empty

                        tags=self_SYMLINK if is_symlink or is_bind else self_FOUND if self.any_valid_search_results and child_index in search_results_indexes else ''

                        cd_index=record.cd_indexes.get(child_index)
                        cd_size=-1
                        cd_size_display=''
                        if cd_index is not None:
                            cd_size=self._customdata_item_size(record,cd_index)
                            if cd_size is None:
                                customdata_indices_to_size.add(cd_index)
                                cd_size_display='...'
                            else:
                                cd_size_display=bytes_to_str(cd_size) if cd_size>=0 else '-'

                        #('data','record','opened','path','size','size_h','ctime','ctime_h','free','free_h','kind')
                        values = (
                            entry_name,'','0',entry_name,size,bytes_to_str(size),
                            mtime,
                            strftime('%Y/%m/%d %H:%M:%S',localtime_catched(mtime)) if mtime else '',
                            -1,'',kind,-1,'','',cd_size,cd_size_display,-1,'',-1,'',
                        )
                        sort_index = ( dir_code if is_dir else non_dir_code , sort_val_func(values[sort_index_local]) )

                        new_items_values.append(
                            (sort_index,values,entry_name,image,bool(has_files),tags,child_index)
                        )

                    tree_insert = tree.insert

                    for sort_index,values,entry_name,image,has_files,tags,child_index in sorted(
                        new_items_values,
                        key=lambda item:item[0],
                        reverse=reverse,
                    ):
                        new_item=tree_insert(item,'end',iid=None,values=values,open=False,text=entry_name,image=image,tags=tags)
                        self_item_to_data_index[new_item]=child_index

                        if has_files:
                            tree_insert(new_item,'end') #dummy_sub_item

                    if customdata_indices_to_size:
                        self._request_customdata_item_sizes(record,customdata_indices_to_size)

                    tree.set(item,'opened','1')
                else:
                    pass

                self.visible_items_uptodate=False
    def get_record_raw_icon(self,record):
        if record.decompressed_customdata:
            return self.ico_record_cd_loaded
        if record.decompressed_filestructure:
            return self.ico_record_cd if record.has_cd() else self.ico_record
        return self.ico_record_raw_cd if record.has_cd() else self.ico_record_raw
    @logwrapper
    def groups_show(self):
        #('data','record','opened','path','size','size_h','ctime','ctime_h','free','free_h','kind')
        self.group_to_item = {}
        self.group_to_size_sum = {}

        self.group_to_size_sum[None]=0
        self.group_to_item[None]=''

        last_group_item=None
        for group in librer_core.groups:
            last_group_item=self.single_group_show(group,focus=False)
        if last_group_item:
            self.sel_item=last_group_item
            self.tree.focus(last_group_item)
            self.wrapped_see(last_group_item)
            self.tree_item_focused(last_group_item)
    def single_group_update_size(self, group):
        sum_size = self.group_to_size_sum[group]
        self.tree.item(
            self.group_to_item[group],
            values=(
                group,group,0,'',sum_size,bytes_to_str(sum_size),0,'',-1,'',
                self.GROUP,-1,'','',-1,'',-1,'',-1,'',
            ),
        )
    def single_group_show(self,group,focus=True):
        self.group_to_size_sum[group]=0
        group_item=self.tree.insert('','end',iid=None,open=False,text=group,image=self.ico_group,tags=self.GROUP)

        self.group_to_item[group] = group_item
        self.single_group_update_size(group)

        if focus:
            self.sel_item = group_item
            self.tree.focus(group_item)
            self.wrapped_see(group_item)

            self.tree_item_focused(group_item)

        return group_item
    def single_record_show_schedule(self,record,expand_groups=True):
        self.new_created_record=record
    def record_tree_metadata(self,record):
        header=record.header
        record_files_list=librer_core.record_files_list
        if getattr(self,'record_file_sizes_source',None) is not record_files_list:
            self.record_file_sizes_source=record_files_list
            self.record_file_sizes=dict(record_files_list)

        record_size=getattr(header,'record_size',-1)
        if type(record_size) is not int or record_size<0:
            record_size=self.record_file_sizes.get(record.file_name,-1)
        cd_size,cd_refs=record_header_column_totals(header)
        if cd_refs<0 and record.decompressed_filestructure:
            cd_refs=len(record.cd_indexes)

        filesystem_items=header.quant_files+header.quant_folders
        return (
            record_size,
            header.scan_path,
            cd_size,
            cd_refs,
            filesystem_items,
        )
    @block_and_log
    def single_record_show(self,record,batch_mode=False):
        #expand_groups=True
        size=record.header.scanned_size

        #('data','record','opened','path','size','size_h','ctime','ctime_h','free','free_h','kind')
        free_space=getattr(record.header,'free',-1)
        if not isinstance(free_space,int) or free_space<0:
            free_space=-1
            free_space_display=''
        else:
            free_space_display=bytes_to_str(free_space)
        (
            record_file_size,
            scan_path,
            cd_size,
            cd_refs,
            filesystem_items,
        )=self.record_tree_metadata(record)
        values = (
            librer_core.get_record_name(record),
            librer_core.get_record_name(record),
            0,
            record.header.scan_path,
            size,
            bytes_to_str(size),
            record.header.creation_time,
            strftime('%Y/%m/%d %H:%M:%S',localtime_catched(record.header.creation_time)),
            free_space,
            free_space_display,
            self.RECORD,
            record_file_size,
            bytes_to_str(record_file_size) if record_file_size>=0 else '-',
            scan_path,
            cd_size,
            bytes_to_str(cd_size) if cd_size>=0 else '-',
            cd_refs,
            fnumber(cd_refs) if cd_refs>=0 else '-',
            filesystem_items,
            fnumber(filesystem_items),
        )

        try:
            group = librer_core.get_record_group(record)
            group_item = self.group_to_item[group]
        except:
            group_item=0
            group=None

        self_tree = self.tree

        record_item=self_tree.insert(group_item,'end',iid=None,values=values,open=False,text=librer_core.get_record_name(record),image=self.get_record_raw_icon(record),tags=self.RECORD_RAW)
        self.item_to_data_index[record_item] = None
        self_tree.insert(record_item,'end',text='dummy') #dummy_sub_item

        if not batch_mode:
            self_tree.item(group_item, open = True)

        self.group_to_size_sum[group]+=size
        if not batch_mode:
            self.single_group_update_size(group)

        if not batch_mode:
            self.tree_sort_item(None)

        self.item_to_record[record_item]=record
        self.record_to_item[record]=record_item

        if not batch_mode:
            self_tree.focus(record_item)
            self.wrapped_see(record_item)

            self.tree_on_select()

        #if expand_groups:
        #else:
        #    self_tree.focus(group_item)
        #    self.wrapped_see(group_item)

        if not batch_mode:
            self.update_records_stats()

        self.record_filename_to_record[record.file_name] = record

        if not batch_mode:
            self.main_update()

        if not batch_mode:
            self.column_sort(self_tree)

        if not batch_mode:
            self.clear_search_results()
    def update_records_stats(self):
        records_len=len(librer_core.records)
        sum_size=0
        quant_files=0
        self.scan_path_2_records=defaultdict(set)

        for record_temp in librer_core.records:
            sum_size+=record_temp.header.scanned_size
            quant_files+=record_temp.header.quant_files

            self.scan_path_2_records[record_temp.header.scan_path].add(record_temp)

        self.widget_tooltip(self.status_records_all,STR('Records in repository  ') + f': {records_len}\n' + STR('Scanned data size      ') + f': {bytes_to_str(sum_size)}\n' + STR('Sum files quantity    ') + f': {fnumber(quant_files)}\n\n' + STR('Click to unload (free memory) data of selected record\nDouble click to unload data of all records.'),False)

        self.status_records_all_configure(STR('Records') + f':{records_len}')
    def system_wrapper(self,to_open):
        try:
            if windows:
                self.status(f'opening: {to_open}')
                startfile(to_open)
            else:
                command=["xdg-open",to_open]
                command_string=' '.join(command)
                self.status(f'executing: "{command_string}"')
                Popen(command,start_new_session=True,env=ENV)
        except Exception as e:
            l_error(f'system_wrapper error:{e}')
            self.status(f'error: {e}')
    @logwrapper
    def open_file(self):
        try:
            item=self.tree.focus()
            record_item,record_name,subpath_list = self.get_item_record(item)
            record = self.item_to_record[record_item]
            file_to_open=normpath(sep.join([record.header.scan_path] + subpath_list))

            l_info(f'open_file {file_to_open=}')

            if path_exists(file_to_open):
                self.system_wrapper(file_to_open)
            else:
                l_error(f'open_file - No File:{file_to_open}')
                self.status(f'No File:{file_to_open}')
        except:
            self.get_info_dialog_on_main().show('error',file_to_open)
            #np seleckcja na grupe
            pass
    @logwrapper
    def open_location(self):
        try:
            item=self.tree.focus()
            record_item,record_name,subpath_list = self.get_item_record(item)
            record = self.item_to_record[record_item]
            path_to_open=dirname(normpath(sep.join([record.header.scan_path] + subpath_list)))

            l_info(f'open_location {path_to_open=}')

            if path_exists(path_to_open):
                self.system_wrapper(path_to_open)
            else:
                l_error(f'open_location - No File:{path_to_open}')
                self.status(f'No Location:{path_to_open}')
        except:
            self.get_info_dialog_on_main().show('error',path_to_open)
            #np seleckcja na grupe
            pass
    @logwrapper
    def clip_copy_full_path_with_file(self):
        try:
            item=self.tree.focus()
            record_item,record_name,subpath_list = self.get_item_record(item)
            record = self.item_to_record[record_item]
            self.main.clipboard_clear()
            self.main.clipboard_append(normpath(sep.join([record.header.scan_path,sep.join(subpath_list)])))

            if subpath_list:
                self.status(STR('Full path copied to clipboard'))
        except:
            #np seleckcja na grupe
            pass
    @logwrapper
    def clip_copy(self,what):
        self.main.clipboard_clear()
        self.main.clipboard_append(what)
        self.status(STR('Copied to clipboard:') + '"' + str(what) + '"')
    def return_results_tree(self,event=None):
        if self.search_in_progress or self.block_processing_stack:
            return 'break'
        if not (item:=self.results_tree.focus()) or item not in self.found_item_to_data:
            return

        self.activate_search_result(item)
        return 'break'
    def activate_search_result(self,item):
        if self.search_in_progress or self.block_processing_stack:
            return False
        result_data=self.found_item_to_data.get(item)
        if result_data is None:
            return False

        record,subpath_list,_index = result_data
        if not self.locate_found_item(item):
            return False

        self.current_record=record
        self.set_search_result_record_index()
        self.set_search_result_indexes(subpath_list)
        raise_window_and_keep_visible(self.main)
        self.tree.focus_set()
        return True
    def double_left_button_results_tree(self,event):
        if self.search_in_progress or self.block_processing_stack:
            return 'break'
        if self.results_tree.identify("region", event.x, event.y) != 'heading':
            if item:=self.results_tree.identify('item',event.x,event.y):
                self.activate_search_result(item)
    def double_left_button(self,event):
        if not self.block_processing_stack:
            tree=event.widget
            if tree.identify("region", event.x, event.y) != 'heading':
                if item:=tree.identify('item',event.x,event.y):
                    if self.tree.tag_has(self.RECORD,item) or self.tree.tag_has(self.RECORD_RAW,item):
                        self.record_info()
                    else:
                        self.main.after_idle(self.show_customdata)
        return "break"
    def _custom_data_preview_is_open(self):
        if not self.text_custom_data_dialog_created:
            return False
        try:
            return self.text_custom_data_dialog.widget.state()!='withdrawn'
        except TclError:
            return False
    def _set_custom_data_preview_content(self,title,message):
        dialog=self.text_custom_data_dialog
        try:
            if dialog.widget.state()=='withdrawn':
                dialog.show(title,message,wait=False)
            else:
                dialog.set_content(title,message)
        except TclError as exc:
            l_error(f'cannot update Custom Data preview: {exc}')
    def _set_custom_data_source_info(self,message):
        self.custom_data_source_info_text=message
        if self.text_custom_data_dialog_created:
            self.text_custom_data_dialog.source_info_button.configure(
                state='normal' if message else 'disabled',
            )
        if self.custom_data_source_info_dialog_created:
            dialog=self.custom_data_source_info_dialog
            try:
                if dialog.widget.state()!='withdrawn':
                    if message:
                        dialog.label.configure(text=message)
                    else:
                        dialog.hide()
            except TclError as exc:
                l_error(f'cannot update Custom Data source information: {exc}')
    def show_custom_data_source_info(self):
        if not self.custom_data_source_info_text:
            return False
        self.get_custom_data_source_info_dialog().show(
            STR('Custom Data source information'),
            self.custom_data_source_info_text,
        )
        return True
    def _ensure_custom_data_preview_worker(self):
        if not hasattr(self,'custom_data_preview_requests'):
            self.custom_data_preview_requests=Queue(maxsize=1)
            self.custom_data_preview_results=Queue(maxsize=1)
            self.custom_data_preview_worker_started=False
            self.custom_data_preview_poll_after=None
            self.custom_data_preview_request_id=getattr(
                self,
                'custom_data_preview_request_id',
                0,
            )
            self.custom_data_preview_pending=False

        if not self.custom_data_preview_worker_started:
            self.custom_data_preview_worker_started=True
            Thread(target=self._custom_data_preview_worker,daemon=True).start()
    def _custom_data_preview_worker(self):
        cached_record_path=None
        cached_record_mtime_ns=None
        cached_record=None

        while True:
            try:
                request=self.custom_data_preview_requests.get(timeout=30)
            except Empty:
                cached_record_path=None
                cached_record_mtime_ns=None
                cached_record=None
                continue
            request_id=request['request_id']
            record_path=request['record_path']

            try:
                record_mtime_ns=os_stat(record_path).st_mtime_ns
                if cached_record_path!=record_path or cached_record_mtime_ns!=record_mtime_ns:
                    cached_record_path=None
                    cached_record_mtime_ns=None
                    cached_record=None

                    preview_record=request['record_class']()
                    if load_error:=preview_record.load(record_path):
                        raise RuntimeError(str(load_error))
                    if os_stat(record_path).st_mtime_ns!=record_mtime_ns:
                        raise RuntimeError('Record changed while loading its Custom Data.')

                    cached_record=preview_record
                    cached_record_path=record_path
                    cached_record_mtime_ns=record_mtime_ns

                if not cached_record.header.items_cd:
                    result={'kind':'none'}
                else:
                    if not cached_record.decompressed_filestructure:
                        if not cached_record.decompress_filestructure():
                            raise RuntimeError('Cannot load the record file structure.')

                    cd_index=cached_record.cd_indexes.get(request['data_index'])
                    if cd_index is None:
                        result={'kind':'none'}
                    else:
                        if type(cd_index) is not int or cd_index<0:
                            raise ValueError(f'invalid Custom Data index: {cd_index!r}')
                        if not cached_record.decompressed_customdata:
                            if not cached_record.decompress_customdata():
                                raise RuntimeError('Cannot load the record Custom Data.')
                        if cd_index>=len(cached_record.customdata):
                            raise ValueError(f'Custom Data index {cd_index} is out of range.')

                        cd_field=cached_record.customdata[cd_index]
                        if not isinstance(cd_field,(tuple,list)) or len(cd_field)<3:
                            raise ValueError(f'invalid Custom Data entry at index {cd_index}.')

                        cd_data=cd_field[2]
                        if not cd_data:
                            result={'kind':'empty'}
                        else:
                            cde_list=getattr(cached_record.header,'cde_list',())
                            if not isinstance(cde_list,(list,tuple)):
                                cde_list=()
                            result={
                                'kind':'data',
                                'file_path':request['file_path'],
                                'text':str(cd_data),
                                'rule_nr':cd_field[0],
                                'returncode':cd_field[1],
                                'cde_list':cde_list,
                            }

                if os_stat(record_path).st_mtime_ns!=record_mtime_ns:
                    cached_record_path=None
                    cached_record_mtime_ns=None
                    cached_record=None
                    raise RuntimeError('Record changed while loading its Custom Data.')
            except Exception as exc:
                result={'kind':'error','message':str(exc)}

            try:
                self.custom_data_preview_results.put_nowait((request_id,result))
            except Full:
                try:
                    self.custom_data_preview_results.get_nowait()
                except Empty:
                    pass
                self.custom_data_preview_results.put_nowait((request_id,result))
    def _schedule_custom_data_preview_poll(self):
        if self.custom_data_preview_poll_after is None:
            self.custom_data_preview_poll_after=self.main.after(
                40,
                self._poll_custom_data_preview_results,
            )
    def _poll_custom_data_preview_results(self):
        self.custom_data_preview_poll_after=None
        latest_result=None

        while True:
            try:
                result_request_id,result=self.custom_data_preview_results.get_nowait()
            except Empty:
                break
            if result_request_id==self.custom_data_preview_request_id:
                latest_result=result

        if latest_result is not None:
            self.custom_data_preview_pending=False
            if self._custom_data_preview_is_open():
                self._display_custom_data_preview_result(latest_result)

        if self.custom_data_preview_pending and self._custom_data_preview_is_open():
            self._schedule_custom_data_preview_poll()
        else:
            self.custom_data_preview_pending=False
    def _display_custom_data_preview_result(self,result):
        kind=result['kind']
        if kind=='none':
            self._set_custom_data_source_info('')
            self._set_custom_data_preview_content(
                STR('Custom Data'),
                STR('No Custom data.'),
            )
            return
        if kind=='empty':
            self._set_custom_data_source_info('')
            self._set_custom_data_preview_content(
                STR('Custom Data'),
                STR('Custom Data is empty'),
            )
            return
        if kind=='error':
            self._set_custom_data_source_info('')
            self._set_custom_data_preview_content(
                STR('Custom Data Info Error'),
                result['message'],
            )
            return

        file_path=result['file_path']
        command_info=STR('Imported custom data')
        shell_info=STR('No')
        timeout=0
        cde_list=result['cde_list']
        rule_nr=result['rule_nr']
        if isinstance(rule_nr,int) and 0<=rule_nr<len(cde_list):
            try:
                (
                    expressions,use_smin,smin_int,use_smax,smax_int,
                    executable,parameters,shell,timeout,crc,
                )=cde_list[rule_nr]
                _command,command_info=get_command(
                    executable,
                    parameters,
                    file_path,
                    shell,
                )
                shell_info=(STR('No'),STR('Yes'))[bool(shell)]
            except (AttributeError,IndexError,TypeError,ValueError):
                command_info=STR('Imported custom data')
                shell_info=STR('No')

        cd_text=result['text']
        source_info=[
            f'{STR("Command")}: {command_info}',
            f'{STR("Shell")}: {shell_info}',
        ]
        if timeout:
            source_info.append(f'{STR("Timeout")}: {timeout}')
        source_info.extend((
            f'{STR("Return code")}: {result["returncode"]}',
            f'{STR("Size")}: {bytes_to_str(asizeof(cd_text))}',
        ))
        self._set_custom_data_source_info('\n'.join(source_info))
        self._set_custom_data_preview_content(
            STR('Custom Data of') + f': {file_path}',
            cd_text,
        )
    def _request_custom_data_preview(self,item,open_dialog=False):
        if open_dialog:
            self.get_text_custom_data_dialog()
        elif not self._custom_data_preview_is_open():
            return False

        self.custom_data_preview_request_id=getattr(
            self,
            'custom_data_preview_request_id',
            0,
        )+1
        request_id=self.custom_data_preview_request_id
        self.custom_data_preview_pending=False
        self._set_custom_data_source_info('')

        if hasattr(self,'custom_data_preview_requests'):
            try:
                self.custom_data_preview_requests.get_nowait()
            except Empty:
                pass

        title=STR('Custom Data')
        no_data_message=STR('No Custom data.')
        if item and item in self.item_to_data_index:
            record_item,record_name,subpath_list=self.get_item_record(item)
            record=self.item_to_record.get(record_item)
            data_index=self.item_to_data_index[item]
            if record and type(data_index) is int and getattr(record.header,'items_cd',0):
                file_path=normpath(sep.join([
                    record.header.scan_path,
                    sep.join(subpath_list),
                ]))
                request={
                    'request_id':request_id,
                    'record_class':record.__class__,
                    'record_path':record.file_path,
                    'file_path':file_path,
                    'data_index':data_index,
                }
                self._set_custom_data_preview_content(
                    title,
                    STR('loading Custom Data ...'),
                )
                self._ensure_custom_data_preview_worker()
                try:
                    self.custom_data_preview_requests.put_nowait(request)
                except Full:
                    try:
                        self.custom_data_preview_requests.get_nowait()
                    except Empty:
                        pass
                    self.custom_data_preview_requests.put_nowait(request)
                self.custom_data_preview_pending=True
                self._schedule_custom_data_preview_poll()
                if open_dialog:
                    self.text_custom_data_dialog.activate()
                return True

        self._set_custom_data_preview_content(title,no_data_message)
        if open_dialog:
            self.text_custom_data_dialog.activate()
        return False
    def custom_data_preview_selection_changed(self,item):
        if self._custom_data_preview_is_open():
            self._request_custom_data_preview(item)
    @logwrapper
    def show_customdata(self):
        if self.block_processing_stack:
            return False
        item=self.tree.focus()
        if not item:
            return False
        kind=self.tree.set(item,'kind')
        if (
            kind in (self.GROUP,self.DIR,self.DIRLINK)
            or self.tree.tag_has(self.RECORD,item)
            or self.tree.tag_has(self.RECORD_RAW,item)
        ):
            return False
        self._request_custom_data_preview(item,open_dialog=True)
        return True
    @restore_status_line
    def record_info(self):
        if self.block_processing_stack or not self.current_record:
            return

        record=self.current_record
        self.processing_off('record_info')
        try:
            self.status(STR('Preparing record information...'),do_log=False)
            self.main.update_idletasks()
            record.prepare_info(include_occupancy=True,translate=STR)
            self.status(STR('Record information ready.'),do_log=False)

            if item:=self.record_to_item.get(record):
                self.tree.item(item,image=self.get_record_raw_icon(record))

            info_dialog=self.get_text_info_dialog()
            info_dialog.debug_record=record
            info_dialog.debug_save_button.configure(state='normal')
            info_dialog.show(STR('Record Info'),librer_core.record_info_alias_wrapper(record,record.txtinfo))
            self.store_text_dialog_fields(info_dialog)
        finally:
            self.processing_on()
    def purify_items_cache(self):
        self_item_to_data_index = self.item_to_data_index
        self_tree_exists = self.tree.exists
        for item in list(self_item_to_data_index):
            if not self_tree_exists(item):
                del self_item_to_data_index[item]
    @restore_status_line
    @block_and_log
    def unload_record(self,record_param=None):
        self.status(STR('Unloading record data...'),do_log=False)
        record=record_param if record_param else self.current_record

        if record:
            record_item = self.record_to_item[record]

            self_tree = self.tree

            self_tree.delete(*self_tree.get_children(record_item))

            if record_item in self.item_to_data_index:
                del self.item_to_data_index[record_item]
                self.purify_items_cache()

            record.unload_filestructure()
            record.unload_customdata()
            customdata_item_sizes=getattr(record,'_customdata_item_sizes',None)
            if isinstance(customdata_item_sizes,dict):
                customdata_item_sizes.clear()

            self_tree.insert(record_item,'end',text='dummy') #dummy_sub_item
            self_tree.set(record_item,'opened','0')
            self_tree.item(record_item, open=False)

            self_tree.item(record_item, image=self.get_record_raw_icon(record),tags=self.RECORD_RAW)
            self.sel_item = record_item

            self.visible_items_update()

            if not record_param:
                self_tree.focus(record_item)
                self.select_and_focus(record_item)
    @restore_status_line
    @block_and_log
    def unload_all_recods(self):
        self.status(STR('Unloading record data...'),do_log=False)
        for record in librer_core.records:
            self.unload_record(record)
def bind_app_globals(namespace):
    """Refresh module globals after librer.py configures runtime paths."""
    globals().update(namespace)
