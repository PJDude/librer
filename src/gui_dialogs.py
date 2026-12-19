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

"""GuiDialogs methods extracted from librer.py."""
import random

from librer import *
from gui_decorators import block, block_and_log, key_press_guard, logwrapper, restore_status_line
from tkinter import Text

class GuiDialogsMixin:
    def main_drop(self, data):
        self.get_scan_dialog()
        self.path_to_scan_entry_var.set(data)
        paths = self.main.splitlist(data)
        path = paths[0]

        self.path_is_dropped=True
        last_path_elem=basename(path)
        self.scan_label_entry_var.set(last_path_elem)

        self.scan_label_entry_values_set={last_path_elem}
        self.scan_label_entry.configure(values=sorted(self.scan_label_entry_values_set))
        self.scan_label_entry.selection_range(0, 'end')

        self.main.after_idle(lambda : self.scan_dialog_show())
    def scan_dialog_drop(self, data):
        if paths := self.main.splitlist(data):
            path = paths[0]
            p_path = normpath(abspath(path))

            self.path_is_dropped=True
            last_path_elem=basename(path)

            self.scan_label_entry_var.set(last_path_elem)
            self.scan_label_entry_values_set={last_path_elem}

            self.scan_label_entry.configure(values=sorted(self.scan_label_entry_values_set))
            self.scan_label_entry.selection_range(0, 'end')

            if path_exists(p_path):
                if isdir(p_path):
                    self.path_to_scan_entry_var.set(p_path)
                else:
                    self.path_to_scan_entry_var.set(dirname(p_path))
            else:
                self.get_info_dialog_on_scan().show(STR('Path does not exist'),str(p_path))
    def tree_focus_out(self):
        tree = self.tree
        item=tree.focus()
        if item:
            tree.selection_set(item)
            self.sel_item=item
    def tree_focus_in(self):
        tree = self.tree
        try:
            item=self.sel_item
            selection = tree.selection()

            if selection:
                tree.selection_remove(*selection)

                if not item:
                    item = selection[0]

            if item:
                self.select_and_focus(item)

        except Exception as e:
            l_error(f'groups_tree_focus_in:{e}')
    def tree_scrollbar_set(self,v1,v2):
        if v1=='0.0' and v2=='1.0':
            self.tree_scrollbar.pack_forget()
        else:
            self.tree_scrollbar.set(v1,v2)
            self.tree_scrollbar.pack(side='right',fill='y',expand=0)
    def results_tree_scrollbar_set(self,v1,v2):
        if v1=='0.0' and v2=='1.0':
            self.results_tree_scrollbar.pack_forget()
        else:
            self.results_tree_scrollbar.set(v1,v2)
            self.results_tree_scrollbar.pack(side='right',fill='y',expand=0)
    def item_has_cd(self,item):
        has_cd=False

        if item in self.item_to_data_index:
            data_index = self.item_to_data_index[item]
            record_item,record_name,subpath_list = self.get_item_record(item)
            record = self.item_to_record[record_item]

            #entry_name = record.fs_names[data_index]
            print("data_index:",data_index)
            if data_index:
                code = record.fs_codes[data_index]
                is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode[code]
        return has_cd
    def widget_tooltip(self,widget,tooltip,type_info_or_help=True):
        self.widget_tooltip_text[widget]=tooltip
        self.widget_tooltip_types[widget]=type_info_or_help
        self.type_info_or_help[widget,tooltip] = type_info_or_help
        widget.bind("<Motion>", lambda event,tooltip_widget=widget : self.motion_on_widget(event,self.get_widget_tooltip_text(tooltip_widget)))
        widget.bind("<Leave>", lambda event : self.widget_leave())
    def get_widget_tooltip_text(self,widget):
        tooltip=self.widget_tooltip_text.get(widget,'')
        return tooltip() if callable(tooltip) else tooltip
    def progress_dialog_search_abort(self):
        self.status(STR("Abort pressed ..."))
        self.action_abort=True
    def progress_dialog_load_abort(self):
        self.status(STR("Abort pressed ..."))
        self.action_abort=True
    def progress_dialog_abort(self):
        self.status(STR("Abort pressed ..."))
        l_info(STR("Abort pressed ..."))
        self.action_abort=True
    def handle_sigint(self):
        self.status("Received SIGINT signal")
        l_warning("Received SIGINT signal")
        self.action_abort=True
    def get_hg_ico(self):
        self.hg_index=(self.hg_index+1) % self.hg_ico_len
        return self.hg_ico[self.hg_index]
    @restore_status_line
    def pre_show(self,on_main_window_dialog=True,new_widget=None):
        self.processing_off(f'pre_show:{new_widget}')

        #self.status("Opening dialog ...")
        self.menubar_unpost()
        self.hide_tooltip()
        self.popup_unpost()

        if on_main_window_dialog:
            if new_widget:
                self.main_locked_by_child=new_widget
    def post_close(self,on_main_window_dialog=True):
        self.main.focus_set()

        if on_main_window_dialog:
            self.main_locked_by_child=None

        self.processing_on()
    def save_modeless_dialog_visibility(self,key,visible):
        visible=bool(visible)
        if self.cfg.get(key)==visible:
            return
        self.cfg.set(key,visible)
        write_error=self.cfg.write()
        if write_error:
            l_error(write_error)
    @restore_status_line
    @block
    def get_text_info_dialog(self):
        if not self.text_info_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.text_info_dialog = TextDialogInfo(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.text_info_dialog.geometry_key='record_info'
            self.fix_text_dialog(self.text_info_dialog)

            self.text_info_dialog.cancel_button.pack_forget()
            self.text_info_dialog.default_action=None
            self.text_info_dialog.focus=self.text_info_dialog.copy_button
            self.text_info_dialog.debug_save_button=Button(
                self.text_info_dialog.area_buttons_edge,
                image=self.ico_save,
                style='Icon.TButton',
                padding=2,
                command=self.record_debug_save,
            )
            self.text_info_dialog.debug_save_button.pack(
                side='right',
                anchor='e',
                padx=2,
                pady=2,
            )
            self.widget_tooltip(
                self.text_info_dialog.debug_save_button,
                STR('Debug save'),
            )
            self.text_info_dialog.debug_record=None
            self.text_info_dialog.debug_save_button.configure(state='disabled')

            self.text_info_dialog_created = True

        return self.text_info_dialog
    @restore_status_line
    @block
    def get_text_custom_data_dialog(self):
        if not self.text_custom_data_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.text_custom_data_dialog = TextDialogInfo(
                self.main,
                self.main_icon_tuple,
                self.bg_color,
                min_width=500,
                min_height=300,
                modal=False,
            )
            self.text_custom_data_dialog.text.configure(height=1)
            self.text_custom_data_dialog.geometry_key='custom_data'
            self.text_custom_data_dialog.visibility_changed=lambda visible: self.save_modeless_dialog_visibility(
                CFG_KEY_SHOW_CUSTOM_DATA_DIALOG,
                visible,
            )
            self.fix_text_dialog(self.text_custom_data_dialog)

            self.text_custom_data_dialog.cancel_button.pack_forget()
            self.text_custom_data_dialog.default_action=None
            self.text_custom_data_dialog.focus=self.text_custom_data_dialog.copy_button
            self.text_custom_data_dialog.text_search_entry.configure(width=9)
            self.text_custom_data_dialog.text_search_info_label.configure(width=5)
            self.text_custom_data_dialog.source_info_button=Button(
                self.text_custom_data_dialog.area_buttons_edge,
                image=self.ico_info,
                style='Icon.TButton',
                padding=2,
                command=self.show_custom_data_source_info,
            )
            self.text_custom_data_dialog.source_info_button.pack(
                side='right',
                anchor='e',
                padx=2,
                pady=2,
            )
            self.widget_tooltip(
                self.text_custom_data_dialog.source_info_button,
                STR('Source details'),
            )
            self.text_custom_data_dialog.source_info_button.configure(state='disabled')
            self.text_custom_data_dialog.area_dummy.grid_remove()

            self.text_custom_data_dialog_created = True

        return self.text_custom_data_dialog
    @restore_status_line
    @block
    def get_custom_data_source_info_dialog(self):
        if not self.custom_data_source_info_dialog_created:
            self.custom_data_source_info_dialog=LabelDialog(
                self.main,
                self.main_icon_tuple,
                self.bg_color,
                min_width=420,
                min_height=140,
                modal=False,
            )
            self.custom_data_source_info_dialog.geometry_key='custom_data_source_info'
            self.custom_data_source_info_dialog.label.configure(
                justify='left',
                anchor='w',
                wraplength=460,
            )
            self.custom_data_source_info_dialog.cancel_button.configure(text=STR('Close'))
            self.custom_data_source_info_dialog_created=True

        return self.custom_data_source_info_dialog
    @restore_status_line
    @block
    def get_simple_question_dialog(self):
        if not self.simple_question_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.simple_question_dialog = LabelDialogQuestion(self.main,(self.ico_record_delete,self.ico_record_delete),self.bg_color,pre_show=self.pre_show,post_close=self.post_close,image=self.ico_warning)
            self.simple_question_dialog.geometry_key='simple_question'

            self.simple_question_dialog.label.configure(justify='left')
            self.simple_question_dialog.cancel_button.configure(text=STR('Cancel'),compound='left')
            try:
                self.simple_question_dialog.label.configure(font=(fixed_width_font(self.simple_question_dialog.widget), 10))
            except:
                try:
                    self.simple_question_dialog.label.configure(font=('TkFixedFont', 10))
                except:
                    pass

            self.simple_question_dialog_created = True

        return self.simple_question_dialog
    def configure_scan_button(self):
        self.scan_button.configure(image=self.ico_start if all(bool(self.CDE_use_var_list[e_local].get())==False for e_local in range(self.CDE_ENTRIES_MAX) ) else self.ico_warning)
    def shell_change(self,e):
        if self.CDE_shell_var_list[e].get():
            #self.open_button[e].configure(state='disabled')
            self.executable_entry[e].grid(row=self.executable_entry_row[e], column=7,sticky='news',columnspan=2)
            self.parameters_entry[e].grid_forget()
        else:
            #self.open_button[e].configure(state='normal')
            self.executable_entry[e].grid(row=self.executable_entry_row[e], column=7,sticky='news',columnspan=1)
            self.parameters_entry[e].grid(row=self.executable_entry_row[e], column=8,sticky='news')
    def use_checkbutton_mod(self,e,do_configure_scan_button=True):
        #do_crc = bool( self.CDE_crc_var_list[e].get() )
        do_crc = False
        do_cd = bool( self.CDE_use_var_list[e].get() )

        if do_cd:
            self.executable_entry[e].configure(state='normal')
            self.parameters_entry[e].configure(state='normal')
            self.shell_checkbutton[e].configure(state='normal')
            self.open_button[e].configure(state='normal')
            self.timeout_entry[e].configure(state='normal')
            self.test_button[e].configure(state='normal')

            self.shell_change(e)

            self.scan_button.configure(image=self.ico_warning)

        else:
            self.executable_entry[e].configure(state='disabled')
            self.parameters_entry[e].configure(state='disabled')
            self.shell_checkbutton[e].configure(state='disabled')
            self.open_button[e].configure(state='disabled')
            self.timeout_entry[e].configure(state='disabled')
            self.test_button[e].configure(state='disabled')

        if do_cd or do_crc:
            self.mask_entry[e].configure(state='normal')
            self.size_min_entry[e].configure(state='normal')
            self.size_max_entry[e].configure(state='normal')
        else:
            self.mask_entry[e].configure(state='disabled')
            self.size_min_entry[e].configure(state='disabled')
            self.size_max_entry[e].configure(state='disabled')

        if do_configure_scan_button:
            self.configure_scan_button()
    def scan_comp_set(self):
        self.scan_compr_var_int.set(int(self.scan_compr_var.get()))
    def scan_max_subprocesses_set(self):
        self.scan_max_subprocesses_var_int.set(int(self.scan_max_subprocesses_var.get()))
    @restore_status_line
    @block
    def get_scan_dialog(self):
        if not self.scan_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.scan_dialog=dialog=GenericDialog(self.main,(self.ico_record_new,self.ico_record_new),self.bg_color,'---',pre_show=self.pre_show,post_close=self.post_close,min_width=800,min_height=550)
            dialog.geometry_key='scan'

            if TkVersion<9.0:
                try:
                    dialog.area_main.drop_target_register(DND_FILES)
                    dialog.area_main.dnd_bind('<<Drop>>', lambda e: self.scan_dialog_drop(e.data) )
                except Exception as dnd_e2:
                    print("DND2 ERROR:",dnd_e2)

            dialog.area_main.grid_columnconfigure(0, weight=1)
            dialog.area_main.grid_rowconfigure(3, weight=1)

            dialog.widget.bind('<Alt_L><p>',lambda event : self.set_path_to_scan())
            dialog.widget.bind('<Alt_L><P>',lambda event : self.set_path_to_scan())
            dialog.widget.bind('<Alt_L><s>',lambda event : self.scan_wrapper())
            dialog.widget.bind('<Alt_L><S>',lambda event : self.scan_wrapper())

            self.scan_dialog_group = None
            ##############

            temp_frame = Frame(dialog.area_main,borderwidth=2,bg=self.bg_color)
            temp_frame.grid(row=0,column=0,sticky='we',padx=4,pady=4)

            ul_lab=Label(temp_frame,text=STR("Label:"),bg=self.bg_color,anchor='w')
            ul_lab.grid(row=0, column=4, sticky='news',padx=4,pady=4)\

            label_tooltip = STR("Internal Label of the record to be created")
            self.widget_tooltip(ul_lab,label_tooltip)
            self.scan_label_entry_var=StringVar(value='')
            self.scan_label_entry_values_set=set()

            self.scan_label_entry=Combobox(temp_frame,textvariable=self.scan_label_entry_var,values=sorted(self.scan_label_entry_values_set) )
            self.scan_label_entry.grid(row=0, column=5, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.scan_label_entry,label_tooltip)

            (path_to_scan_label := Label(temp_frame,text=STR("Path:"),bg=self.bg_color,anchor='w')).grid(row=0, column=0, sticky='news',padx=4,pady=4)
            self.widget_tooltip(path_to_scan_label,STR("Path to scan"))

            self.path_to_scan_entry_var=StringVar(value=self.last_dir)
            path_to_scan_entry = Entry(temp_frame,textvariable=self.path_to_scan_entry_var)
            path_to_scan_entry.grid(row=0, column=1, sticky='news',padx=4,pady=4)
            self.widget_tooltip(path_to_scan_entry,STR("Path to scan"))

            self.add_path_button = Button(temp_frame,width=18,image = self.ico_open, command=self.set_path_to_scan,underline=0)
            self.add_path_button.grid(row=0, column=2, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.add_path_button,STR("Set path to scan."))

            self.add_dev_button = Menubutton(temp_frame,width=18,image = self.ico_drive,underline=0)
            self.add_dev_button.grid(row=0, column=3, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.add_dev_button,STR("Select device to scan."))

            if running_in_flatpak():
                self.add_dev_button.configure(state='disabled')
            else:
                self.drives_menu = Menu(self.add_dev_button, tearoff=0,postcommand=self.set_dev_to_scan_menu)
                self.add_dev_button["menu"] = self.drives_menu

            temp_frame.grid_columnconfigure(1, weight=1)

            ##############
            self.scan_button = Button(dialog.area_buttons,width=12,text=STR("Scan"),compound='left',command=self.scan_wrapper,underline=0)
            self.scan_button.pack(side='right',padx=4,pady=4)
            dialog.default_action=self.scan_button.invoke
            self.widget_tooltip(self.scan_button,STR('Start scanning.\n\nIf any Custom Data Extractor is enabled it will be executed\nwith every file that meets its criteria (mask & size).'))

            self.scan_cancel_button = Button(dialog.area_buttons,width=12,text=STR("Cancel"),command=self.scan_dialog_hide_wrapper)
            #,image=self.ico_stop
            #,compound='left'
            self.scan_cancel_button.pack(side='left',padx=4,pady=4)

            (scan_options_frame := Frame(dialog.area_buttons,bg=self.bg_color)).pack(side='right',padx=4,pady=4)
            #.grid(row=1,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            self.scan_compr_var = IntVar()
            self.scan_compr_var_int = IntVar()

            self.scan_max_subprocesses_var = IntVar()
            self.scan_max_subprocesses_var_int = IntVar()

            default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
            self.scan_compr_var.set(default_compression)
            self.scan_compr_var_int.set(default_compression)

            default_max_subprocesses = self.cfg.get(CFG_KEY_MAX_SUBPROCESSES)
            self.scan_max_subprocesses_var.set(default_max_subprocesses)
            self.scan_max_subprocesses_var_int.set(default_max_subprocesses)

            (compr_label := Label(scan_options_frame, text=STR('Compression:'),bg=self.bg_color,relief='flat')).pack(side='left',padx=2,pady=2)
            (compr_scale := Scale(scan_options_frame, variable=self.scan_compr_var, orient='horizontal',from_=0, to=22,command=lambda x : self.scan_comp_set(),style="TScale",length=160)).pack(fill='x',side='left',expand=1,padx=2)
            (compr_in_label := Label(scan_options_frame, textvariable=self.scan_compr_var_int,width=3,bg=self.bg_color,relief='groove',borderwidth=2)).pack(side='left',padx=2,pady=2)
            compr_tooltip = lambda: STR('Compression level for this new record.\nHigher values reduce file size but take longer.\nConfigured default:') + f" {self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)}."
            self.widget_tooltip(compr_scale,compr_tooltip)
            self.widget_tooltip(compr_label,compr_tooltip)
            self.widget_tooltip(compr_in_label,compr_tooltip)

            (max_subprocesses_value := Label(scan_options_frame, textvariable=self.scan_max_subprocesses_var_int,width=3,bg=self.bg_color,relief='groove',borderwidth=2)).pack(side='right',padx=2,pady=2)
            (max_subprocesses_scale := Scale(scan_options_frame, variable=self.scan_max_subprocesses_var, orient='horizontal',from_=1, to=max(1,cpu_count() or 1),command=lambda x : self.scan_max_subprocesses_set(),style="TScale",length=160)).pack(fill='x',side='right',expand=1,padx=2)
            (max_subprocesses_label := Label(scan_options_frame, text=STR('Max CDE subprocesses:'),bg=self.bg_color,relief='flat')).pack(side='left',padx=2,pady=2)
            max_subprocesses_tooltip = STR("Maximum number of Custom Data Extractor subprocesses\nthat may run at once. This scan dialog overrides\nthe configured default.")
            self.widget_tooltip(max_subprocesses_scale,max_subprocesses_tooltip)
            self.widget_tooltip(max_subprocesses_label,max_subprocesses_tooltip)
            self.widget_tooltip(max_subprocesses_value,max_subprocesses_tooltip)

            self.single_device=BooleanVar()
            single_device_button = Checkbutton(dialog.area_buttons,text=STR('one device mode'),variable=self.single_device)
            single_device_button.pack(side='right',padx=2,pady=2)
            self.single_device.set(self.cfg_get(CFG_KEY_SINGLE_DEVICE))
            self.widget_tooltip(single_device_button,STR("Don't cross device boundaries (mount points, bindings etc.) - recommended"))

            dialog.focus=self.scan_cancel_button

            ############
            temp_frame3 = LabelFrame(dialog.area_main,text=STR('Custom Data Extractors:'),borderwidth=2,bg=self.bg_color,takefocus=False)
            temp_frame3.grid(row=3,column=0,sticky='news',padx=4,pady=4,columnspan=3,ipadx=4,ipady=4)

            sf_par3 = SFrame(temp_frame3,bg=self.bg_color)
            sf_par3.pack(fill='both',expand=True,side='top')
            self.cde_frame = cde_frame = sf_par3.frame()

            (lab_criteria := Label(cde_frame,text=STR('% File criteria'),bg=self.bg_color,anchor='n',relief='groove',bd=2)).grid(row=0, column=2,sticky='news',columnspan=3)
            (lab_command := Label(cde_frame,text=STR('Custom Data extractor command'),bg=self.bg_color,anchor='n',relief='groove',bd=2)).grid(row=0, column=5,sticky='news',columnspan=4)
            (lab_mask := Label(cde_frame,text=STR('File Mask'),bg=self.bg_color,anchor='n',relief='groove',bd=2)).grid(row=1, column=2,sticky='news')
            (lab_min := Label(cde_frame,image=self.ico_bigger,bg=self.bg_color,anchor='center',relief='groove',bd=2,width=40)).grid(row=1, column=3,sticky='news')
            (lab_max := Label(cde_frame,image=self.ico_smaller,bg=self.bg_color,anchor='center',relief='groove',bd=2,width=40)).grid(row=1, column=4,sticky='news')
            (lab_shell := Label(cde_frame,image=self.ico_shell,bg=self.bg_color,anchor='center',relief='groove',bd=2)).grid(row=1, column=5,sticky='news')
            (lab_open := Label(cde_frame,text='',bg=self.bg_color,anchor='n')).grid(row=1, column=6,sticky='news')
            (lab_exec := Label(cde_frame,text=STR('Executable'),bg=self.bg_color,anchor='n',relief='groove',bd=2)).grid(row=1, column=7,sticky='news')
            (lab_pars  := Label(cde_frame,text=STR('Parameters'),bg=self.bg_color,anchor='n',relief='groove',bd=2)).grid(row=1, column=8,sticky='news')
            (lab_timeout := Label(cde_frame,image=self.ico_timeout,bg=self.bg_color,anchor='center',relief='groove',bd=2,width=3)).grid(row=1, column=9,sticky='news')
            (lab_test := Label(cde_frame,image=self.ico_test_col,bg=self.bg_color,anchor='center',relief='groove',bd=2)).grid(row=1, column=10,sticky='news')

            up_tooltip = STR('UP_TOOLTIP')
            use_tooltip = STR("Mark to use CD Extractor")
            mask_tooltip = STR('MASK_TOOLTIP')
            size_common_tooltip = STR('SIZE_TOOLTIP')
            max_tooltip = 'Maximum file size.' + '\n\n' + size_common_tooltip
            min_tooltip = 'Minimum file size.' + '\n\n'+ size_common_tooltip
            exec_tooltip = STR('EXEC_TOOLTIP')
            pars_tooltip = STR('PARS_TOOLTIP')
            shell_tooltip = STR('SHELL_TOOLTIP')
            open_tooltip = STR('OPEN_TOOLTIP')
            timeout_tooltip = STR('TIMEOUT_TOOLTIP')
            test_tooltip_common = STR('TEST_TOOLTIP_COMMOMN')
            test_tooltip = STR('TEST_TOOLTIP') + test_tooltip_common

            self_widget_tooltip = self.widget_tooltip

            #self_widget_tooltip(lab_use,use_tooltip)
            self_widget_tooltip(lab_mask,mask_tooltip)
            self_widget_tooltip(lab_min,min_tooltip)
            self_widget_tooltip(lab_max,max_tooltip)
            self_widget_tooltip(lab_exec,exec_tooltip)
            self_widget_tooltip(lab_pars,pars_tooltip)
            self_widget_tooltip(lab_shell,shell_tooltip)
            self_widget_tooltip(lab_open,open_tooltip)
            self_widget_tooltip(lab_timeout,timeout_tooltip)
            self_widget_tooltip(lab_test,test_tooltip)
            #self_widget_tooltip(lab_crc,crc_tooltip)

            self.CDE_ENTRIES_MAX = 16

            self.CDE_use_var_list = []
            self.CDE_mask_var_list=[]
            self.CDE_size_min_var_list=[]
            self.CDE_size_max_var_list=[]
            self.CDE_executable_var_list=[]
            self.CDE_parameters_var_list=[]
            self.CDE_shell_var_list=[]
            self.CDE_timeout_var_list=[]
            self.CDE_crc_var_list=[]

            self.up_button={}
            self.mask_entry={}
            self.size_min_entry={}
            self.size_max_entry={}
            self.use_checkbutton={}
            self.executable_entry={}
            self.executable_entry_row={}
            self.parameters_entry={}
            self.shell_checkbutton={}
            self.open_button={}
            self.timeout_entry={}
            self.test_button={}
            self.crc_entry={}

            for e in range(self.CDE_ENTRIES_MAX):
                self.CDE_use_var_list.append(BooleanVar())
                self.CDE_mask_var_list.append(StringVar())
                self.CDE_size_min_var_list.append(StringVar())
                self.CDE_size_max_var_list.append(StringVar())
                self.CDE_executable_var_list.append(StringVar())
                self.CDE_parameters_var_list.append(StringVar())
                self.CDE_shell_var_list.append(BooleanVar())
                self.CDE_timeout_var_list.append(StringVar())
                self.CDE_crc_var_list.append(BooleanVar())

                row = e+2

                self.up_button[e] = Button(cde_frame,image=self.ico_up,command = lambda x=e : self.cde_up(x) )

                if row>2:
                    self.up_button[e].grid(row=row,column=0,sticky='news')

                self.use_checkbutton[e] = Checkbutton(cde_frame,variable=self.CDE_use_var_list[e],command = lambda x=e : self.use_checkbutton_mod(x))
                self.use_checkbutton[e].grid(row=row,column=1,sticky='news')

                self.mask_entry[e] = Entry(cde_frame,textvariable=self.CDE_mask_var_list[e])
                self.mask_entry[e].grid(row=row, column=2,sticky='news')

                self.size_min_entry[e] = Entry(cde_frame,textvariable=self.CDE_size_min_var_list[e],width=6)
                self.size_min_entry[e].grid(row=row, column=3,sticky ='news')

                self.size_max_entry[e] = Entry(cde_frame,textvariable=self.CDE_size_max_var_list[e],width=6)
                self.size_max_entry[e].grid(row=row, column=4,sticky ='news')

                self.shell_checkbutton[e] = Checkbutton(cde_frame,variable=self.CDE_shell_var_list[e],command = lambda x=e : self.shell_change(x))
                self.shell_checkbutton[e].grid(row=row, column=5,sticky='news')

                self.open_button[e] = Button(cde_frame,image=self.ico_open,command = lambda x=e : self.cde_entry_open(x) )
                self.open_button[e].grid(row=row,column=6,sticky='news')

                self.executable_entry[e] = Entry(cde_frame,textvariable=self.CDE_executable_var_list[e])
                self.executable_entry_row[e] = row
                self.executable_entry[e].grid(row=row, column=7,sticky='news')

                self.parameters_entry[e] = Entry(cde_frame,textvariable=self.CDE_parameters_var_list[e])
                self.parameters_entry[e].grid(row=row, column=8,sticky='news')

                self.timeout_entry[e] = Entry(cde_frame,textvariable=self.CDE_timeout_var_list[e],width=3)
                self.timeout_entry[e].grid(row=row, column=9,sticky='news')

                self.test_button[e] = Button(cde_frame,image=self.ico_test,command = lambda x=e : self.cde_test(x) )
                self.test_button[e].grid(row=row,column=10,sticky='news')

                #self.crc_entry[e] = Checkbutton(cde_frame,variable=self.CDE_crc_var_list[e],command = lambda x=e : self.use_checkbutton_mod(x))
                #self.crc_entry[e].grid(row=row, column=9,sticky='news')

                self.widget_tooltip(self.up_button[e],up_tooltip)
                self.widget_tooltip(self.mask_entry[e],mask_tooltip)
                self.widget_tooltip(self.size_min_entry[e],min_tooltip)
                self.widget_tooltip(self.size_max_entry[e],max_tooltip)
                self.widget_tooltip(self.use_checkbutton[e],use_tooltip)
                self.widget_tooltip(self.executable_entry[e],exec_tooltip)
                self.widget_tooltip(self.parameters_entry[e],pars_tooltip)
                self.widget_tooltip(self.shell_checkbutton[e],shell_tooltip)
                self.widget_tooltip(self.open_button[e],open_tooltip)
                self.widget_tooltip(self.timeout_entry[e],timeout_tooltip)
                self.widget_tooltip(self.test_button[e],test_tooltip)
                #self.widget_tooltip(self.crc_entry[e],crc_tooltip)

            cde_frame.grid_columnconfigure(2, weight=2)
            cde_frame.grid_columnconfigure(7, weight=2)
            cde_frame.grid_columnconfigure(8, weight=1)

            self.scan_dialog_created = True

        return self.scan_dialog
    def fix_text_dialog(self,dialog):
        dialog.text_search_label.configure(image=self.ico_search_text,text='',compound='left',bg=self.bg_color)
        dialog.text_search_prev_button.configure(image=self.ico_left)
        dialog.text_search_next_button.configure(image=self.ico_right)
        dialog.copy_button.configure(
            image=self.ico['copy'],
            text='',
            compound='image',
            width=0,
            style='Icon.TButton',
            padding=2,
        )
        dialog.copy_message_title=STR('Copy')
        dialog.copy_message_text=STR('Copied to clipboard.')

        dialog.text.configure(bg=self.bg_content,fg=self.fg_content)
        dialog.text.configure(bg=self.bg_content,fg=self.fg_content)

        self.widget_tooltip(dialog.copy_button,STR('Copy'))
        self.widget_tooltip(dialog.text_search_prev_button,STR('Previous match') + ' (Shift+F3)')
        self.widget_tooltip(dialog.text_search_next_button,STR('Next match') + ' (F3)')
        self.widget_tooltip(dialog.text_search_case_sensitive_checkbutton,STR('Case sensitive'))
        self.widget_tooltip(dialog.text_search_info_label,STR('index of selected text match / total matches'))

        dialog.text_search_var.set(self.cfg_get(CFG_KEY_SEARCH_TXT_STRING))
        dialog.text_search_case_sensitive_var.set(self.cfg_get(CFG_KEY_SEARCH_TXT_CS))
    def store_text_dialog_fields(self,dialog):
        self.cfg.set(CFG_KEY_SEARCH_TXT_STRING,dialog.text_search_var.get())
        self.cfg.set(CFG_KEY_SEARCH_TXT_CS,dialog.text_search_case_sensitive_var.get())
    @restore_status_line
    @block
    def get_progress_dialog_on_scan(self):
        if not self.progress_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.progress_dialog_on_scan = ProgressDialog(
                self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,
                pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),
                post_close=lambda : self.post_close(on_main_window_dialog=False),
                ShowCompressionProgress=True,
            )
            self.progress_dialog_on_scan.lab_l3.configure(text=STR('Compression:'))
            self.progress_dialog_on_scan.remember_geometry=False

            self.progress_dialog_on_scan.command_on_close = self.progress_dialog_abort

            self.widget_tooltip(self.progress_dialog_on_scan.abort_button,'')
            self.progress_dialog_on_scan_created = True

        return self.progress_dialog_on_scan
    @restore_status_line
    @block
    def get_simple_progress_dialog_on_scan(self):
        if not self.simple_progress_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.simple_progress_dialog_on_scan = ProgressDialog(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False),ShowProgress=False,min_width=400,min_height=200)
            self.simple_progress_dialog_on_scan.geometry_key='simple_progress_scan'

            self.simple_progress_dialog_on_scan.command_on_close = self.progress_dialog_abort

            self.widget_tooltip(self.simple_progress_dialog_on_scan.abort_button,'Abort test')

            str_simple_progress_dialog_scan_abort_button = str(self.simple_progress_dialog_on_scan.abort_button)
            self.tooltip_message[str_simple_progress_dialog_scan_abort_button]='Abort test.'

            self.simple_progress_dialog_on_scan_created = True

        return self.simple_progress_dialog_on_scan
    @restore_status_line
    @block
    def get_info_dialog_on_main(self):
        if not self.info_dialog_on_main_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_main = LabelDialog(self.main,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=True,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=True))
            self.info_dialog_on_main.geometry_key='info_main'
            self.info_dialog_on_main_created = True

        return self.info_dialog_on_main
    @restore_status_line
    @block
    def get_info_dialog_on_settings(self):
        if not self.info_dialog_on_settings_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_settings = LabelDialog(self.settings_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.info_dialog_on_settings.geometry_key='info_settings'
            self.info_dialog_on_settings_created = True

        return self.info_dialog_on_settings
    @restore_status_line
    @block
    def get_info_dialog_on_scan(self):
        if not self.info_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.info_dialog_on_scan = LabelDialog(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.info_dialog_on_scan.geometry_key='info_scan'
            self.info_dialog_on_scan_created = True

        return self.info_dialog_on_scan
    @restore_status_line
    @block
    def get_text_dialog_on_scan(self):
        if not self.text_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.text_dialog_on_scan = TextDialogInfo(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.text_dialog_on_scan.geometry_key='text_scan'
            self.fix_text_dialog(self.text_dialog_on_scan)
            self.text_dialog_on_scan.cancel_button.configure(text=STR('Close'))

            self.text_dialog_on_scan_created = True

        return self.text_dialog_on_scan
    @restore_status_line
    @block
    def get_text_ask_dialog_on_scan(self):
        if not self.text_ask_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.text_ask_dialog_on_scan = TextDialogQuestion(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False),image=self.ico_warning)
            self.text_ask_dialog_on_scan.geometry_key='text_ask_scan'
            self.fix_text_dialog(self.text_ask_dialog_on_scan)
            self.text_ask_dialog_on_scan.cancel_button.configure(text=STR('Cancel'))

            self.text_ask_dialog_on_scan_created = True

        return self.text_ask_dialog_on_scan
    @restore_status_line
    @block
    def get_ask_dialog_on_scan(self):
        if not self.ask_dialog_on_scan_created:
            self.status(STR("Creating dialog ..."))

            self.ask_dialog_on_scan = LabelDialogQuestion(self.scan_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False),image=self.ico_warning)
            self.ask_dialog_on_scan.geometry_key='ask_scan'
            self.ask_dialog_on_scan_created = True

        return self.ask_dialog_on_scan
    @restore_status_line
    @block
    def get_progress_dialog_on_main(self):
        if not self.progress_dialog_on_main_created:
            self.status(STR("Creating dialog ..."))

            self.progress_dialog_on_main = ProgressDialog(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.progress_dialog_on_main.geometry_key='progress_main'
            self.progress_dialog_on_main.set_mins(300, 100)
            self.progress_dialog_on_main.command_on_close = self.progress_dialog_abort

            self.progress_dialog_on_main.abort_button.configure(command=librer_core.abort)

            self.progress_dialog_on_main.progr1.grid_forget()
            self.progress_dialog_on_main.progr2.grid_forget()

            self.progress_dialog_on_main.lab_l1.grid_forget()
            self.progress_dialog_on_main.lab_l2.grid_forget()

            self.progress_dialog_on_main.lab_r1.grid_forget()
            self.progress_dialog_on_main.lab_r2.grid_forget()

            self.progress_dialog_on_main_created = True

        return self.progress_dialog_on_main
    @restore_status_line
    @block
    def get_foreign_import_progress_dialog(self):
        if not self.foreign_import_progress_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.foreign_import_progress_dialog = ProgressDialog(
                self.main,self.main_icon_tuple,self.bg_color,
                pre_show=self.pre_show,post_close=self.post_close,
                ShowCompressionProgress=True,
            )
            self.foreign_import_progress_dialog.geometry_key='foreign_import_progress'
            self.foreign_import_progress_dialog.command_on_close = self.progress_dialog_abort
            self.foreign_import_progress_dialog.abort_button.configure(
                text=STR('Abort'),image=self.ico_abort,compound='left',width=15,
                command=self.progress_dialog_abort,state='normal',
            )
            self.foreign_import_progress_dialog.abort_single_button.pack_forget()
            self.foreign_import_progress_dialog.lab_l1.configure(text=STR('Records:'))
            self.foreign_import_progress_dialog.lab_l3.configure(text=STR('Compression:'))
            for widget in (
                self.foreign_import_progress_dialog.progr2,
                self.foreign_import_progress_dialog.lab_l2,
                self.foreign_import_progress_dialog.lab_r2,
            ):
                widget.grid_remove()
            self.foreign_import_progress_dialog.remember_geometry=False
            self.foreign_import_progress_dialog_created = True

        return self.foreign_import_progress_dialog
    @restore_status_line
    @block
    def get_progress_dialog_on_search(self):
        if not self.progress_dialog_on_search_created:
            self.status(STR("Creating dialog ..."))

            self.progress_dialog_on_search = ProgressDialog(self.search_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.progress_dialog_on_search.geometry_key='progress_search'
            self.progress_dialog_on_search.command_on_close = self.progress_dialog_search_abort
            self.widget_tooltip(self.progress_dialog_on_search.abort_button,STR('Abort searching.'))

            self.progress_dialog_on_search_created = True

        return self.progress_dialog_on_search
    def repack_to_local(self):
        self.repack_dialog_do_it = True
        self.repack_dialog.hide()
    def repack_comp_set(self):
        self.repack_compr_var_int.set(int(self.repack_compr_var.get()))
    def wii_import_comp_set(self):
        self.wii_import_compr_var_int.set(int(self.wii_import_compr_var.get()))
    def cathy_import_comp_set(self):
        self.cathy_import_compr_var_int.set(int(self.cathy_import_compr_var.get()))
    @restore_status_line
    @block
    def get_repack_dialog(self):
        self.repack_dialog_do_it=False

        if not self.repack_dialog_created:

            self.repack_dialog=GenericDialog(self.main,self.main_icon_tuple,self.bg_color,STR('Rename / Repack record'),pre_show=self.pre_show,post_close=self.post_close,min_width=400,min_height=200)
            self.repack_dialog.geometry_key='repack'
            self.repack_cd_var = BooleanVar()
            #self.repack_crc_var = BooleanVar()
            self.repack_compr_var = IntVar()
            self.repack_compr_var_int = IntVar()
            self.repack_label_var = StringVar()

            #self.repack_cd_var.set(self.cfg.get(CFG_KEY_repack_cd))
            #self.repack_crc_var.set(self.cfg.get(CFG_KEY_repack_crc))

            self.repack_compr_var.set(9)
            self.repack_compr_var_int.set(9)
            self.repack_label_var.set('')

            (label_frame := LabelFrame(self.repack_dialog.area_main,text=STR('Record Label'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=0,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            Entry(label_frame,textvariable=self.repack_label_var).pack(expand='yes',fill='x',padx=2,pady=2)

            (repack_frame := LabelFrame(self.repack_dialog.area_main,text=STR('Data options'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=1,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            self.repack_dialog.area_main.grid_columnconfigure( 0, weight=1)
            self.repack_dialog.area_main.grid_columnconfigure( 1, weight=1)

            self.repack_dialog.area_main.grid_rowconfigure( 2, weight=1)

            self.repack_cd_cb = Checkbutton(repack_frame,text=STR("Keep 'Custom Data'"),variable=self.repack_cd_var)

            self.repack_cd_cb.grid(row=0, column=0, sticky='wens',padx=4,pady=4)
            self.widget_tooltip(self.repack_cd_cb,STR('Keep Custom Data when repacking the record.'))

            repack_frame.grid_columnconfigure( 0, weight=1)

            (repack_frame_compr := LabelFrame(self.repack_dialog.area_main,text=STR('Compression (0-22)'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=2,column=0,sticky='news',padx=4,pady=4,columnspan=2)

            repack_compression_scale=Scale(repack_frame_compr, variable=self.repack_compr_var, orient='horizontal',from_=0, to=22,command=lambda x : self.repack_comp_set(),style="TScale")
            repack_compression_scale.pack(fill='x',side='left',expand=1,padx=2)
            repack_compression_value=Label(repack_frame_compr, textvariable=self.repack_compr_var_int,width=3,bg=self.bg_color,relief='ridge')
            repack_compression_value.pack(side='right',padx=2,pady=2)
            repack_compression_tooltip=STR('Compression level for the repacked record.\nHigher values reduce file size but take longer.')
            self.widget_tooltip(repack_compression_scale,repack_compression_tooltip)
            self.widget_tooltip(repack_compression_value,repack_compression_tooltip)

            self.repack_proceed_button=Button(self.repack_dialog.area_buttons, text=STR('Proceed'), width=14 , command= self.repack_to_local)
            self.repack_proceed_button.pack(side='left', anchor='n',padx=5,pady=5)
            self.repack_dialog.default_action=self.repack_proceed_button.invoke
            Button(self.repack_dialog.area_buttons, text=STR('Close'), width=14, command=self.repack_dialog.hide ).pack(side='right', anchor='n',padx=5,pady=5)

            self.repack_dialog_created = True
        return self.repack_dialog
    def cathy_import_dialog_name_state(self):
        self.cathy_import_label_entry.configure(state='disabled' if self.cathy_import_separate.get() else 'normal')
    @restore_status_line
    @block
    def get_cathy_import_dialog(self):
        self.cathy_import_dialog_do_it=False

        if not self.cathy_import_dialog_created:
            self.cathy_import_dialog=GenericDialog(self.main,self.main_icon_tuple,self.bg_color,STR('Cathy Import Records'),pre_show=self.pre_show,post_close=self.post_close,min_width=400,min_height=200)
            self.cathy_import_dialog.geometry_key='cathy_import'
            self.cathy_import_separate = BooleanVar()
            self.cathy_import_separate.set(False)
            self.cathy_import_compr_var = IntVar()
            self.cathy_import_compr_var_int = IntVar()
            self.cathy_import_label_var = StringVar()

            default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
            self.cathy_import_compr_var.set(default_compression)
            self.cathy_import_compr_var_int.set(default_compression)

            self.cathy_import_brief_label=Label(self.cathy_import_dialog.area_main,text='',bd=2,bg=self.bg_color,takefocus=False,relief='groove',anchor='w',justify='left')
            self.cathy_import_brief_label.grid(row=0,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            try:
                self.cathy_import_brief_label.configure(font=(fixed_width_font(self.cathy_import_brief_label), 10))
            except:
                try:
                    self.cathy_import_brief_label.configure(font=('TkFixedFont', 10))
                except:
                    pass

            #(label_frame := LabelFrame(self.cathy_import_dialog.area_main,text='Record Label',bd=2,bg=self.bg_color,takefocus=False)).grid(row=1,column=0,sticky='news',padx=4,pady=4,columnspan=2)

            (cathy_import_frame := LabelFrame(self.cathy_import_dialog.area_main,text=STR('Options'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=2,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            self.cathy_import_dialog.area_main.grid_columnconfigure( 0, weight=1)
            self.cathy_import_dialog.area_main.grid_columnconfigure( 1, weight=1)

            self.cathy_import_dialog.area_main.grid_rowconfigure( 2, weight=1)

            self.cathy_import_separate_cb = Checkbutton(cathy_import_frame,text=' ' + STR('Separate record per each disk (not recommended)'),variable=self.cathy_import_separate,command = self.cathy_import_dialog_name_state)
            self.cathy_import_separate_cb.grid(row=0, column=0, sticky='wens',padx=4,pady=4,columnspan=2)
            self.widget_tooltip(self.cathy_import_separate_cb,STR('Create a separate record for every disk.\nThis can create many records.'))

            Label(cathy_import_frame,text=STR('Common record label:'),bg=self.bg_color,anchor='w').grid(row=1, column=0, sticky='wens',padx=4,pady=4)
            self.cathy_import_label_entry = Entry(cathy_import_frame,textvariable=self.cathy_import_label_var)
            self.cathy_import_label_entry.grid(row=1, column=1, sticky='wens',padx=4,pady=4)

            cathy_import_frame.grid_columnconfigure( 1, weight=1)

            (cathy_import_frame_compr := LabelFrame(self.cathy_import_dialog.area_main,text=STR('Compression (0-22)'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=3,column=0,sticky='news',padx=4,pady=4,columnspan=2)

            cathy_compression_scale=Scale(cathy_import_frame_compr, variable=self.cathy_import_compr_var, orient='horizontal',from_=0, to=22,command=lambda x : self.cathy_import_comp_set(),style="TScale")
            cathy_compression_scale.pack(fill='x',side='left',expand=1,padx=2)
            cathy_compression_value=Label(cathy_import_frame_compr, textvariable=self.cathy_import_compr_var_int,width=3,bg=self.bg_color,relief='ridge')
            cathy_compression_value.pack(side='right',padx=2,pady=2)
            import_compression_tooltip=STR('Compression level for this import.\nHigher values reduce file size but take longer.')
            self.widget_tooltip(cathy_compression_scale,import_compression_tooltip)
            self.widget_tooltip(cathy_compression_value,import_compression_tooltip)

            self.cathy_import_proceed_button=Button(self.cathy_import_dialog.area_buttons, text=STR('Proceed'), width=14 , command=self.cathy_import_to_local)
            self.cathy_import_proceed_button.pack(side='left', anchor='n',padx=5,pady=5)
            self.cathy_import_dialog.default_action=self.cathy_import_proceed_button.invoke
            Button(self.cathy_import_dialog.area_buttons, text=STR('Close'), width=14, command=self.cathy_import_dialog.hide ).pack(side='right', anchor='n',padx=5,pady=5)

            self.cathy_import_dialog_created = True

        return self.cathy_import_dialog
    def wii_import_dialog_name_state(self):
        self.wii_import_label_entry.configure(state='disabled' if self.wii_import_separate.get() else 'normal')
    @restore_status_line
    @block
    def get_wii_import_dialog(self):
        self.wii_import_dialog_do_it=False

        if not self.wii_import_dialog_created:
            self.wii_import_dialog=GenericDialog(self.main,self.main_icon_tuple,self.bg_color,STR('Where Is It ? Import Records'),pre_show=self.pre_show,post_close=self.post_close,min_width=400,min_height=200)
            self.wii_import_dialog.geometry_key='wii_import'
            self.wii_import_separate = BooleanVar()
            self.wii_import_separate.set(False)
            self.wii_import_compr_var = IntVar()
            self.wii_import_compr_var_int = IntVar()
            self.wii_import_label_var = StringVar()

            default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
            self.wii_import_compr_var.set(default_compression)
            self.wii_import_compr_var_int.set(default_compression)

            self.wii_import_brief_label=Label(self.wii_import_dialog.area_main,text='',bd=2,bg=self.bg_color,takefocus=False,relief='groove',anchor='w',justify='left')
            self.wii_import_brief_label.grid(row=0,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            try:
                self.wii_import_brief_label.configure(font=(fixed_width_font(self.wii_import_brief_label), 10))
            except:
                try:
                    self.wii_import_brief_label.configure(font=('TkFixedFont', 10))
                except:
                    pass

            #(label_frame := LabelFrame(self.wii_import_dialog.area_main,text='Record Label',bd=2,bg=self.bg_color,takefocus=False)).grid(row=1,column=0,sticky='news',padx=4,pady=4,columnspan=2)

            (wii_import_frame := LabelFrame(self.wii_import_dialog.area_main,text=STR('Options'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=2,column=0,sticky='news',padx=4,pady=4,columnspan=2)
            self.wii_import_dialog.area_main.grid_columnconfigure( 0, weight=1)
            self.wii_import_dialog.area_main.grid_columnconfigure( 1, weight=1)

            self.wii_import_dialog.area_main.grid_rowconfigure( 2, weight=1)

            self.wii_import_separate_cb = Checkbutton(wii_import_frame,text=' ' + STR('Separate record per each disk (not recommended)'),variable=self.wii_import_separate,command = self.wii_import_dialog_name_state)
            self.wii_import_separate_cb.grid(row=0, column=0, sticky='wens',padx=4,pady=4,columnspan=2)
            self.widget_tooltip(self.wii_import_separate_cb,STR('Create a separate record for every disk.\nThis can create many records.'))

            Label(wii_import_frame,text=STR('Common record label:'),bg=self.bg_color,anchor='w').grid(row=1, column=0, sticky='wens',padx=4,pady=4)
            self.wii_import_label_entry = Entry(wii_import_frame,textvariable=self.wii_import_label_var)
            self.wii_import_label_entry.grid(row=1, column=1, sticky='wens',padx=4,pady=4)

            wii_import_frame.grid_columnconfigure( 1, weight=1)

            (wii_import_frame_compr := LabelFrame(self.wii_import_dialog.area_main,text=STR('Compression (0-22)'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=3,column=0,sticky='news',padx=4,pady=4,columnspan=2)

            wii_compression_scale=Scale(wii_import_frame_compr, variable=self.wii_import_compr_var, orient='horizontal',from_=0, to=22,command=lambda x : self.wii_import_comp_set(),style="TScale")
            wii_compression_scale.pack(fill='x',side='left',expand=1,padx=2)
            wii_compression_value=Label(wii_import_frame_compr, textvariable=self.wii_import_compr_var_int,width=3,bg=self.bg_color,relief='ridge')
            wii_compression_value.pack(side='right',padx=2,pady=2)
            import_compression_tooltip=STR('Compression level for this import.\nHigher values reduce file size but take longer.')
            self.widget_tooltip(wii_compression_scale,import_compression_tooltip)
            self.widget_tooltip(wii_compression_value,import_compression_tooltip)

            self.wii_import_proceed_button=Button(self.wii_import_dialog.area_buttons, text=STR('Proceed'), width=14 , command=self.wii_import_to_local)
            self.wii_import_proceed_button.pack(side='left', anchor='n',padx=5,pady=5)
            self.wii_import_dialog.default_action=self.wii_import_proceed_button.invoke
            Button(self.wii_import_dialog.area_buttons, text=STR('Close'), width=14, command=self.wii_import_dialog.hide ).pack(side='right', anchor='n',padx=5,pady=5)

            self.wii_import_dialog_created = True

        return self.wii_import_dialog
    @restore_status_line
    @block
    def get_entry_ask_dialog(self):
        if not self.entry_ask_dialog_created:
            self.status(STR("Creating dialog ..."))
            self.entry_ask_dialog = EntryDialogQuestion(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.entry_ask_dialog.geometry_key='entry_ask'
            self.entry_ask_dialog.cancel_button.configure(text=STR('Cancel'))

            self.entry_ask_dialog_created = True
        return self.entry_ask_dialog
    @restore_status_line
    @block
    def get_foreign_import_dialog(self):
        if not self.foreign_import_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.foreign_import_dialog=ForeignImportDialog(
                self.main,self.main_icon_tuple,self.bg_color,
                pre_show=self.pre_show,post_close=self.post_close,
            )
            self.foreign_import_dialog.geometry_key='foreign_import'
            self.foreign_import_dialog.label.configure(text=STR('Choose how to import the selected file(s):'))
            self.foreign_import_dialog.combined_radio.configure(text=STR('One combined record'))
            self.foreign_import_dialog.separate_radio.configure(text=STR('Separate records for each input'))
            self.foreign_import_dialog.name_label.configure(text=STR('Record name:'))
            self.foreign_import_dialog.compression_label.configure(text=STR('Compression:'))
            self.foreign_import_dialog.group_label.configure(
                text=STR('Import group (blank for no group):')
            )
            group_tooltip=STR('Type a group name to create it. Leave blank for no group.')
            self.widget_tooltip(self.foreign_import_dialog.group_label,group_tooltip)
            self.widget_tooltip(self.foreign_import_dialog.group_combobox,group_tooltip)
            compression_tooltip=STR('Compression level for this import.\nHigher values reduce file size but take longer.')
            self.widget_tooltip(self.foreign_import_dialog.compression_label,compression_tooltip)
            self.widget_tooltip(self.foreign_import_dialog.compression_scale,compression_tooltip)
            self.widget_tooltip(self.foreign_import_dialog.compression_value,compression_tooltip)
            self.foreign_import_dialog.ok_button.configure(text=STR('OK'))
            self.foreign_import_dialog.cancel_button.configure(text=STR('Cancel'))
            self.foreign_import_dialog.empty_name_message=STR('Enter a record name.')
            self.foreign_import_dialog_created=True

        return self.foreign_import_dialog
    @restore_status_line
    @block
    def get_assign_to_group_dialog(self):
        if not self.assign_to_group_dialog_created:
            self.status(STR("Creating dialog ..."))
            self.assign_to_group_dialog = ComboboxDialogQuestion(self.main,self.main_icon_tuple,self.bg_color,pre_show=self.pre_show,post_close=self.post_close)
            self.assign_to_group_dialog.geometry_key='assign_to_group'
            self.assign_to_group_dialog_created = True
        return self.assign_to_group_dialog
    @restore_status_line
    @block
    def get_settings_dialog(self):
        if not self.settings_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.settings_dialog=GenericDialog(
                self.main,
                self.main_icon_tuple,
                self.bg_color,
                STR('Settings'),
                pre_show=self.pre_show,
                post_close=self.post_close,
                min_width=600,
                min_height=760,
            )
            self.settings_dialog.geometry_key='settings_narrow'

            settings_scroll=SFrame(self.settings_dialog.area_main,bg=self.bg_color)
            settings_scroll.grid(row=0,column=0,sticky='nsew')
            self.settings_dialog.area_main.grid_columnconfigure(0,weight=1)
            self.settings_dialog.area_main.grid_rowconfigure(0,weight=1)
            sfdma=settings_scroll.frame()

            general_frame=LabelFrame(sfdma,text=STR('General options'),borderwidth=2,bg=self.bg_color)
            general_frame.grid(row=0,column=0,sticky='wens',padx=3,pady=3)

            language_theme_frame=Frame(general_frame,bg=self.bg_color)
            language_theme_frame.grid(row=0,column=0,sticky='ew')
            language_theme_frame.grid_columnconfigure(0,weight=1,uniform='language_theme')
            language_theme_frame.grid_columnconfigure(1,weight=1,uniform='language_theme')

            language_frame=Frame(language_theme_frame,bg=self.bg_color)
            language_frame.grid(row=0,column=0,sticky='ew')
            language_frame.grid_columnconfigure(1,weight=1)
            language_label=Label(language_frame,text=STR('Language:'),anchor='w',width=10)
            language_label.grid(row=0,column=0,sticky='w',padx=4,pady=4)

            self.lang_var = StringVar()
            language_labels = {code: name for name, code in langs.lang_dict.items()}
            european_language_codes = [
                ('Armenian', 'hy'),
                ('Belarusian', 'be'),
                ('Bulgarian', 'bg'),
                ('Czech', 'cs'),
                ('Danish', 'da'),
                ('Dutch', 'nl'),
                ('Estonian', 'et'),
                ('Finnish', 'fi'),
                ('French', 'fr'),
                ('German', 'de'),
                ('Greek', 'el'),
                ('Hungarian', 'hu'),
                ('Italian', 'it'),
                ('Lithuanian', 'lt'),
                ('Norwegian', 'no'),
                ('Portuguese', 'pt_BR'),
                ('Romanian', 'ro'),
                ('Russian', 'ru'),
                ('Slovak', 'sk'),
                ('Spanish', 'es'),
                ('Swedish', 'sv'),
                ('Turkish', 'tr'),
                ('Ukrainian', 'uk'),
            ]
            other_language_codes = [
                ('Arabic', 'ar'),
                ('Bengali', 'bn'),
                ('Chinese (Simplified)', 'zh_CN'),
                ('Hindi', 'hi'),
                ('Indonesian', 'id'),
                ('Japanese', 'ja'),
                ('Korean', 'ko'),
                ('Persian', 'fa'),
                ('Thai', 'th'),
                ('Urdu', 'ur'),
                ('Vietnamese', 'vi'),
            ]
            language_names = ['Polski', 'English']
            language_names.extend(
                language_labels[code] for _, code in sorted(european_language_codes)
            )
            language_names.extend(
                language_labels[code] for _, code in sorted(other_language_codes)
            )
            language_width=max(16,max(map(len,language_names)))
            self.lang_cb = Combobox(
                language_frame,
                values=language_names,
                textvariable=self.lang_var,
                state='readonly',
                width=language_width,
            )
            self.lang_cb.grid(row=0,column=1,sticky='ew',padx=4,pady=4)
            self.lang_cb.bind('<<ComboboxSelected>>', self.settings_language_preview)
            language_tooltip=STR('Choose the language used by the interface.')
            self.widget_tooltip(language_label,language_tooltip)
            self.widget_tooltip(self.lang_cb,language_tooltip)

            theme_frame=Frame(language_theme_frame,bg=self.bg_color)
            theme_frame.grid(row=0,column=1,sticky='ew')
            theme_frame.grid_columnconfigure(1,weight=1)
            theme_label=Label(theme_frame,text=STR('Theme') + ':',anchor='w',width=10)
            theme_label.grid(row=0,column=0,sticky='w',padx=4,pady=4)
            self.theme_var = StringVar()

            self.theme_cb = Combobox(theme_frame,values=list(self.themes_combos.keys()),textvariable=self.theme_var,state='readonly',width=16)
            self.theme_cb.grid(row=0,column=1,sticky='ew',padx=4,pady=4)
            self.theme_cb.bind('<<ComboboxSelected>>', self.settings_theme_preview)
            theme_tooltip=STR('Preview the selected theme immediately.')
            self.widget_tooltip(theme_label,theme_tooltip)
            self.widget_tooltip(self.theme_cb,theme_tooltip)

            # Closing the dialog with its window close button or Escape should
            # have the same rollback behavior as the Cancel button.
            self.settings_dialog.command_on_close = self.settings_cancel

            general_frame.grid_columnconfigure(0,weight=1)
            general_options_frame=Frame(general_frame,bg=self.bg_color)
            general_options_frame.grid(row=1,column=0,sticky='ew')
            general_options_frame.grid_columnconfigure(0,weight=1)
            general_options_frame.grid_columnconfigure(1,weight=1)

            self.show_tooltips_help_var = BooleanVar()
            self.tooltips_help_cb = Checkbutton(general_options_frame,text=' ' + STR('Show help tooltips'),variable=self.show_tooltips_help_var)
            self.tooltips_help_cb.grid(row=0,column=0,sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.tooltips_help_cb,STR('Show help text when hovering over controls.'))

            self.show_tooltips_info_var = BooleanVar()
            self.tooltips_info_cb = Checkbutton(general_options_frame,text=' ' + STR('Show info tooltips'),variable=self.show_tooltips_info_var)
            self.tooltips_info_cb.grid(row=1,column=0,sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.tooltips_info_cb,STR('Show extra information in tooltips\nwhen hovering over records and status fields.'))

            self.groups_collapsed_var = BooleanVar()
            self.tooltips_gc = Checkbutton(general_options_frame,text=' ' + STR('Groups collapsed at startup'),variable=self.groups_collapsed_var)
            self.tooltips_gc.grid(row=2,column=0,sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.tooltips_gc,STR('Collapse grouped records when the application starts.'))

            self.column_time_var = BooleanVar()
            self.column_time_cb = Checkbutton(general_options_frame,text=' ' + STR('Show \'Time\' column'),variable=self.column_time_var,command=self.settings_columns_preview)
            self.column_time_cb.grid(row=3,column=0,sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.column_time_cb,STR('Show or hide the modified-time column\nin the record list.'))

            self.column_size_var = BooleanVar()
            self.column_size_cb = Checkbutton(general_options_frame,text=' ' + STR("Show 'Size' column"),variable=self.column_size_var,command=self.settings_columns_preview)
            self.column_size_cb.grid(row=4,column=0,sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.column_size_cb,STR('Show or hide the total size of files found during scanning.'))

            self.column_free_var = BooleanVar()
            self.column_free_cb = Checkbutton(general_options_frame,text=' ' + STR('Show \'Free\' column'),variable=self.column_free_var,command=self.settings_columns_preview)
            self.column_free_cb.grid(row=5,column=0,sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.column_free_cb,STR('Show or hide the free-space column\nin the record list.'))

            self.column_record_size_var=BooleanVar()
            self.column_record_size_cb=Checkbutton(
                general_options_frame,
                text=' ' + STR('Show \'Rec size\' column'),
                variable=self.column_record_size_var,
                command=self.settings_columns_preview,
            )
            self.column_record_size_cb.grid(row=0,column=1,sticky='news',padx=4,pady=4)
            self.widget_tooltip(
                self.column_record_size_cb,
                STR('Show or hide the record file size column.'),
            )

            self.column_scan_path_var=BooleanVar()
            self.column_scan_path_cb=Checkbutton(
                general_options_frame,
                text=' ' + STR('Show \'Scan path\' column'),
                variable=self.column_scan_path_var,
                command=self.settings_columns_preview,
            )
            self.column_scan_path_cb.grid(row=1,column=1,sticky='news',padx=4,pady=4)
            self.widget_tooltip(
                self.column_scan_path_cb,
                STR('Show or hide the scanned path column.'),
            )

            self.column_cd_size_var=BooleanVar()
            self.column_cd_size_cb=Checkbutton(
                general_options_frame,
                text=' ' + STR('Show \'CD size\' column'),
                variable=self.column_cd_size_var,
                command=self.settings_columns_preview,
            )
            self.column_cd_size_cb.grid(row=2,column=1,sticky='news',padx=4,pady=4)
            self.widget_tooltip(
                self.column_cd_size_cb,
                STR('Show or hide the extracted Custom Data size column.'),
            )

            self.column_cd_refs_var=BooleanVar()
            self.column_cd_refs_cb=Checkbutton(
                general_options_frame,
                text=' ' + STR('Show \'CD refs\' column'),
                variable=self.column_cd_refs_var,
                command=self.settings_columns_preview,
            )
            self.column_cd_refs_cb.grid(row=3,column=1,sticky='news',padx=4,pady=4)
            self.widget_tooltip(
                self.column_cd_refs_cb,
                STR('Show or hide the Custom Data references column.'),
            )

            self.column_fs_items_var=BooleanVar()
            self.column_fs_items_cb=Checkbutton(
                general_options_frame,
                text=' ' + STR('Show \'FS items\' column'),
                variable=self.column_fs_items_var,
                command=self.settings_columns_preview,
            )
            self.column_fs_items_cb.grid(row=4,column=1,sticky='news',padx=4,pady=4)
            self.widget_tooltip(
                self.column_fs_items_cb,
                STR('Show or hide the file system item count column.'),
            )

            self.main_tree_column_options=(
                ('size_h',CFG_KEY_column_size,self.column_size_var),
                ('ctime_h',CFG_KEY_column_time,self.column_time_var),
                ('free_h',CFG_KEY_column_free,self.column_free_var),
                ('record_size_h',CFG_KEY_column_record_size,self.column_record_size_var),
                ('scan_path',CFG_KEY_column_scan_path,self.column_scan_path_var),
                ('cd_size_h',CFG_KEY_column_cd_size,self.column_cd_size_var),
                ('cd_refs_h',CFG_KEY_column_cd_refs,self.column_cd_refs_var),
                ('fs_items_h',CFG_KEY_column_fs_items,self.column_fs_items_var),
            )

            self.max_subprocesses_var=IntVar()
            self.max_subprocesses_display_var=IntVar()

            parallel_frame=LabelFrame(sfdma,text=STR('Parallel processing'),borderwidth=2,bg=self.bg_color)
            parallel_frame.grid(row=2,column=0,sticky='wens',padx=3,pady=3)
            max_subprocesses_label=Label(parallel_frame,text=STR('Default maximum subprocesses:'),bg=self.bg_color,anchor='w')
            max_subprocesses_label.grid(row=0,column=0,sticky='w',padx=4,pady=2)
            max_subprocesses_scale=Scale(parallel_frame,variable=self.max_subprocesses_var,orient='horizontal',from_=1,to=max(1,cpu_count() or 1),length=150,command=self.max_subprocesses_set,style='TScale')
            max_subprocesses_scale.grid(row=0,column=1,padx=4,pady=2)
            max_subprocesses_value=Label(parallel_frame,textvariable=self.max_subprocesses_display_var,width=3,bg=self.bg_color,relief='ridge')
            max_subprocesses_value.grid(row=0,column=2,sticky='e',padx=4,pady=2)
            max_subprocesses_tooltip=STR('Limits simultaneous subprocesses in search.\nSets the default for Custom Data extraction.\nThe scan dialog can override this value.')
            self.widget_tooltip(max_subprocesses_label,max_subprocesses_tooltip)
            self.widget_tooltip(max_subprocesses_scale,max_subprocesses_tooltip)
            self.widget_tooltip(max_subprocesses_value,max_subprocesses_tooltip)
            parallel_frame.grid_columnconfigure(0,weight=1)

            compression_frame=LabelFrame(sfdma,text=STR('Data compression'),borderwidth=2,bg=self.bg_color)
            compression_frame.grid(row=1,column=0,sticky='wens',padx=3,pady=3)

            self.default_compression_var = IntVar()
            self.default_compression_display_var = IntVar()
            compression_label=Label(compression_frame,text=STR('Default compression level:'),bg=self.bg_color,anchor='w')
            compression_label.grid(row=0,column=0,sticky='w',padx=4,pady=2)
            compression_scale=Scale(compression_frame,variable=self.default_compression_var,orient='horizontal',from_=0,to=22,length=150,command=self.default_compression_set,style='TScale')
            compression_scale.grid(row=0,column=1,padx=4,pady=2)
            compression_value=Label(compression_frame,textvariable=self.default_compression_display_var,width=3,bg=self.bg_color,relief='ridge')
            compression_value.grid(row=0,column=2,sticky='e',padx=4,pady=2)
            compression_tooltip=STR('Default compression for new records from scans and imports.\nHigher levels make records smaller, but take longer to save.')
            self.widget_tooltip(compression_label,compression_tooltip)
            self.widget_tooltip(compression_scale,compression_tooltip)
            self.widget_tooltip(compression_value,compression_tooltip)
            compression_frame.grid_columnconfigure(0,weight=1)

            scan_frame=LabelFrame(sfdma,text=STR('Scanning'),borderwidth=2,bg=self.bg_color)
            scan_frame.grid(row=3,column=0,sticky='wens',padx=3,pady=3)

            self.scan_hidden_var = BooleanVar()
            self.scan_hidden_cb = Checkbutton(scan_frame,text=' ' + STR('Include hidden files / folders in scan'),variable=self.scan_hidden_var)
            self.scan_hidden_cb.grid(row=0, column=0, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.scan_hidden_cb,STR('Include hidden files and folders when scanning.'))

            separator = ';' if windows else ':'
            exclude_frame=LabelFrame(scan_frame, text=STR("Exclude in scan") + f" (glob expressions, separator sign: '{separator}' )",borderwidth=2,bg=self.bg_color)
            exclude_frame.grid(row=1,column=0,sticky='wens',padx=3,pady=3,columnspan=3)

            self.exclude_var = StringVar()
            self.exclude_entry = Entry(exclude_frame,textvariable=self.exclude_var)
            self.exclude_entry.pack(expand='yes',fill="both",padx=3,pady=3)
            self.widget_tooltip(self.exclude_entry,STR('Exclude files or folders matching these patterns\nfrom scans.'))
            scan_frame.grid_columnconfigure(0,weight=1)

            self.check_duplicate_path_var = BooleanVar()
            self.check_duplicate_path_cb = Checkbutton(scan_frame,text=' ' + STR('Ask before replacing records with the same scanned path'),variable=self.check_duplicate_path_var)
            self.check_duplicate_path_cb.grid(row=3, column=0, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.check_duplicate_path_cb,STR('Ask before replacing records that already use\nthis scan path.'))

            search_frame=LabelFrame(sfdma, text=STR("Search options"),borderwidth=2,bg=self.bg_color)
            search_frame.grid(row=4, column=0,sticky='wens',padx=3,pady=3)

            self.search_after_action_var = BooleanVar()
            self.search_after_action0_cb = Radiobutton(search_frame,text=' ' + STR('Close dialog after searching'),variable=self.search_after_action_var,value=0)
            self.search_after_action0_cb.grid(row=0, column=0, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.search_after_action0_cb,STR('Close the search dialog when searching finishes.'))

            self.search_after_action1_cb = Radiobutton(search_frame,text=' ' + STR('Show search results dialog after searching'),variable=self.search_after_action_var,value=1)
            self.search_after_action1_cb.grid(row=1, column=0, sticky='news',padx=4,pady=4)
            self.widget_tooltip(self.search_after_action1_cb,STR('Show the search results dialog after searching finishes.'))

            self.select_first_search_result_var = BooleanVar()
            self.select_first_search_result_cb = Checkbutton(search_frame,text=' ' + STR('Select first search result after searching'),variable=self.select_first_search_result_var)
            self.select_first_search_result_cb.grid(row=2, column=0, sticky='news',padx=0,pady=4)
            self.widget_tooltip(self.select_first_search_result_cb,STR('Select the first search result after searching.'))

            self.expand_search_results_var = BooleanVar()
            self.expand_search_results_cb = Checkbutton(search_frame,text=' ' + STR('Expand records in search results'),variable=self.expand_search_results_var)
            self.expand_search_results_cb.grid(row=3, column=0, sticky='news',padx=0,pady=4)
            self.widget_tooltip(self.expand_search_results_cb,STR('Expand records containing matches in the search results dialog.'))

            self.search_results_column_size_var=BooleanVar()
            self.search_results_column_size_cb=Checkbutton(
                search_frame,
                text=' ' + STR("Show 'Size' column in search results"),
                variable=self.search_results_column_size_var,
                command=self.settings_results_columns_preview,
            )
            self.search_results_column_size_cb.grid(row=4,column=0,sticky='news',padx=0,pady=4)
            self.widget_tooltip(
                self.search_results_column_size_cb,
                STR('Show or hide the size column in the search results window.'),
            )

            self.search_results_column_time_var=BooleanVar()
            self.search_results_column_time_cb=Checkbutton(
                search_frame,
                text=' ' + STR("Show 'Time' column in search results"),
                variable=self.search_results_column_time_var,
                command=self.settings_results_columns_preview,
            )
            self.search_results_column_time_cb.grid(row=5,column=0,sticky='news',padx=0,pady=4)
            self.widget_tooltip(
                self.search_results_column_time_cb,
                STR('Show or hide the time column in the search results window.'),
            )

            sfdma.grid_columnconfigure(0,weight=1)
            bfr=self.settings_dialog.area_buttons

            Button(bfr, text=STR('Set defaults'),width=16, command=self.settings_reset).pack(side='left', anchor='n',padx=5,pady=5)
            self.settings_ok_button=Button(bfr, text='OK', width=16, command=self.settings_ok)
            self.settings_ok_button.pack(side='left', anchor='n',padx=5,pady=5,fill='both')
            self.settings_dialog.default_action=self.settings_ok_button.invoke
            self.cancel_button=Button(bfr, text=STR('Cancel'), width=16 ,command=self.settings_cancel )
            self.cancel_button.pack(side='right', anchor='n',padx=5,pady=5)

            self.settings_dialog_created = True

            self.settings = [
                (self.show_tooltips_help_var,CFG_KEY_SHOW_TOOLTIPS_HELP),
                (self.show_tooltips_info_var,CFG_KEY_SHOW_TOOLTIPS_INFO),
                (self.groups_collapsed_var,CFG_KEY_groups_collapse),
                (self.scan_hidden_var,CFG_KEY_include_hidden),
                (self.check_duplicate_path_var,CFG_KEY_check_duplicate_path),
                (self.column_time_var,CFG_KEY_column_time),
                (self.column_size_var,CFG_KEY_column_size),
                (self.column_free_var,CFG_KEY_column_free),
                (self.column_record_size_var,CFG_KEY_column_record_size),
                (self.column_scan_path_var,CFG_KEY_column_scan_path),
                (self.column_cd_size_var,CFG_KEY_column_cd_size),
                (self.column_cd_refs_var,CFG_KEY_column_cd_refs),
                (self.column_fs_items_var,CFG_KEY_column_fs_items),
                (self.select_first_search_result_var,CFG_KEY_SELECT_SEARCH_RESULT),
                (self.search_after_action_var,CFG_KEY_after_action),
                (self.expand_search_results_var,CFG_KEY_expand_search_results),
                (self.search_results_column_size_var,CFG_KEY_SEARCH_RESULTS_COLUMN_SIZE),
                (self.search_results_column_time_var,CFG_KEY_SEARCH_RESULTS_COLUMN_TIME),
                (self.default_compression_var,CFG_KEY_DEFAULT_COMPRESSION_LEVEL),
                (self.max_subprocesses_var,CFG_KEY_MAX_SUBPROCESSES),
            ]

            self.settings_str = [
                (self.lang_var,CFG_LANG),
                (self.theme_var,CFG_THEME),
                (self.exclude_var,CFG_EXCLUDE)
            ]

        self.show_tooltips_help_var.set(self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_HELP))
        self.show_tooltips_info_var.set(self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_INFO))
        self.groups_collapsed_var.set(self.cfg.get(CFG_KEY_groups_collapse))
        self.scan_hidden_var.set(self.cfg.get(CFG_KEY_include_hidden))
        self.check_duplicate_path_var.set(self.cfg.get(CFG_KEY_check_duplicate_path))
        self.column_time_var.set(self.cfg.get(CFG_KEY_column_time))
        self.column_size_var.set(self.cfg.get(CFG_KEY_column_size))
        self.column_free_var.set(self.cfg.get(CFG_KEY_column_free))
        self.column_record_size_var.set(self.cfg.get(CFG_KEY_column_record_size))
        self.column_scan_path_var.set(self.cfg.get(CFG_KEY_column_scan_path))
        self.column_cd_size_var.set(self.cfg.get(CFG_KEY_column_cd_size))
        self.column_cd_refs_var.set(self.cfg.get(CFG_KEY_column_cd_refs))
        self.column_fs_items_var.set(self.cfg.get(CFG_KEY_column_fs_items))
        self.select_first_search_result_var.set(self.cfg.get(CFG_KEY_SELECT_SEARCH_RESULT))
        self.search_after_action_var.set(self.cfg.get(CFG_KEY_after_action))
        self.expand_search_results_var.set(self.cfg.get(CFG_KEY_expand_search_results))
        self.search_results_column_size_var.set(
            self.cfg.get(CFG_KEY_SEARCH_RESULTS_COLUMN_SIZE)
        )
        self.search_results_column_time_var.set(
            self.cfg.get(CFG_KEY_SEARCH_RESULTS_COLUMN_TIME)
        )
        default_compression = self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)
        self.default_compression_var.set(default_compression)
        self.default_compression_display_var.set(default_compression)
        max_subprocesses=self.cfg.get(CFG_KEY_MAX_SUBPROCESSES)
        self.max_subprocesses_var.set(max_subprocesses)
        self.max_subprocesses_display_var.set(max_subprocesses)
        self.lang_var.set(self.cfg_get(CFG_LANG))
        self.theme_var.set(self.cfg_get(CFG_THEME))
        self.exclude_var.set(self.cfg_get(CFG_EXCLUDE))

        return self.settings_dialog
    def default_compression_set(self,value):
        self.default_compression_display_var.set(int(float(value)))
    def max_subprocesses_set(self,value):
        self.max_subprocesses_display_var.set(int(float(value)))
    def settings_columns_preview(self):
        displaycolumns=tuple(
            column
            for column,_key,variable in self.main_tree_column_options
            if variable.get()
        )
        if tuple(self.tree['displaycolumns'])!=displaycolumns:
            self.tree['displaycolumns']=displaycolumns
            self.real_display_columns=('#0',)+displaycolumns
            self.update_main_column_width()
    def settings_results_columns_preview(self):
        if not self.search_results_dialog_created:
            return
        displaycolumns=tuple(
            column
            for column,variable in (
                ('size_h',self.search_results_column_size_var),
                ('ctime_h',self.search_results_column_time_var),
            )
            if variable.get()
        )
        if tuple(self.results_tree['displaycolumns'])!=displaycolumns:
            self.results_tree['displaycolumns']=displaycolumns
        self.fit_search_results_columns()
    def settings_reset(self):
        _ = {var.set(cfg_defaults[key]) for var,key in self.settings}
        _ = {var.set(cfg_defaults[key]) for var,key in self.settings_str}
        self.default_compression_display_var.set(cfg_defaults[CFG_KEY_DEFAULT_COMPRESSION_LEVEL])
        self.max_subprocesses_display_var.set(cfg_defaults[CFG_KEY_MAX_SUBPROCESSES])
        self.settings_language_preview()
        self.settings_theme_preview()
        self.settings_columns_preview()
        self.settings_results_columns_preview()
    def refresh_dialog_layouts(self):
        seen=set()
        for dialog in self.__dict__.values():
            if isinstance(dialog,GenericDialog) and id(dialog) not in seen:
                seen.add(id(dialog))
                dialog.refresh_layout()
    def translate_existing_ui(self,old_language,new_language):
        def build_translations(source_language):
            translations={}
            ambiguous=set()
            for source_text in langs.STR_DICT:
                old_text=langs.STR(source_text,source_language)
                new_text=langs.STR(source_text,new_language)
                if not old_text or old_text==new_text or old_text in ambiguous:
                    continue
                previous=translations.get(old_text)
                if previous is not None and previous!=new_text:
                    translations.pop(old_text,None)
                    ambiguous.add(old_text)
                else:
                    translations[old_text]=new_text
            return translations

        translations=build_translations(old_language)
        english_translations=build_translations('en')

        ordered_translations=sorted(translations.items(),key=lambda item:len(item[0]),reverse=True)

        def translate_text(value):
            if not isinstance(value,str) or not value:
                return value
            if value in translations:
                return translations[value]
            if value in english_translations:
                return english_translations[value]
            for old_text,new_text in ordered_translations:
                pattern=r'(?<!\w)' + re.escape(old_text) + r'(?!\w)'
                value=re.sub(pattern,lambda _match: new_text,value)
            return value

        visited=set()

        def update_menu(menu):
            menu_id=str(menu)
            if menu_id in visited:
                return
            visited.add(menu_id)
            try:
                last_index=menu.index('end')
            except Exception:
                return
            if last_index is None:
                return
            for index in range(last_index+1):
                try:
                    item_type=menu.type(index)
                    if item_type in ('command','checkbutton','radiobutton','cascade'):
                        old_label=menu.entrycget(index,'label')
                        new_label=translate_text(old_label)
                        if new_label!=old_label:
                            menu.entryconfigure(index,label=new_label)
                    if item_type=='cascade':
                        menu_path=menu.entrycget(index,'menu')
                        if menu_path:
                            update_menu(menu.nametowidget(menu_path))
                except Exception:
                    continue

        def update_widget(widget):
            widget_id=str(widget)
            if widget_id in visited:
                return
            visited.add(widget_id)

            try:
                old_text=widget.cget('text')
                new_text=translate_text(old_text)
                if new_text!=old_text:
                    widget.configure(text=new_text)
            except Exception:
                pass

            try:
                widget_class=widget.winfo_class()
                if widget_class in {
                    'Label','TLabel','Button','TButton','Checkbutton',
                    'TCheckbutton','Radiobutton','TRadiobutton',
                    'Menubutton','TMenubutton','Message',
                }:
                    text_variable=widget.cget('textvariable')
                    if text_variable:
                        old_text=widget.getvar(text_variable)
                        new_text=translate_text(old_text)
                        if new_text!=old_text:
                            widget.setvar(text_variable,new_text)
            except Exception:
                pass

            try:
                if widget.winfo_class()=='Toplevel':
                    old_title=widget.title()
                    new_title=translate_text(old_title)
                    if new_title!=old_title:
                        widget.title(new_title)
            except Exception:
                pass

            try:
                if widget.winfo_class()=='TNotebook':
                    for tab in widget.tabs():
                        old_text=widget.tab(tab,'text')
                        new_text=translate_text(old_text)
                        if new_text!=old_text:
                            widget.tab(tab,text=new_text)
            except Exception:
                pass

            try:
                if (
                    widget.winfo_class()=='Text'
                    and widget is not getattr(self,'about_star_label',None)
                ):
                    old_contents=widget.get('1.0','end-1c')
                    new_contents=translate_text(old_contents)
                    if new_contents!=old_contents:
                        old_state=widget.cget('state')
                        widget.configure(state='normal')
                        widget.delete('1.0','end')
                        widget.insert('1.0',new_contents)
                        widget.configure(state=old_state)
            except Exception:
                pass

            if isinstance(widget,Treeview):
                try:
                    columns=('#0',)+tuple(widget['columns'])
                    tree_heading_keys={
                        '#0':'Name',
                        'size_h':'Size',
                        'ctime_h':'Time',
                        'free_h':'Free',
                        'record_size_h':'Rec size',
                        'scan_path':'Scan path',
                        'cd_size_h':'CD size',
                        'cd_refs_h':'CD refs',
                        'fs_items_h':'FS items',
                    }
                    for column in columns:
                        heading_text=widget.heading(column,'text')
                        if widget is self.tree and column in tree_heading_keys:
                            sort_indicator=''
                            for indicator in (' \u25BC',' \u25B2'):
                                if heading_text.endswith(indicator):
                                    sort_indicator=indicator
                                    break
                            new_heading_text=langs.STR(
                                tree_heading_keys[column],
                                new_language,
                            )
                            self.org_label[column]=new_heading_text
                            new_heading_text+=sort_indicator
                        else:
                            new_heading_text=translate_text(heading_text)
                        if new_heading_text!=heading_text:
                            widget.heading(column,text=new_heading_text)
                except Exception:
                    pass

            try:
                menu_path=widget.cget('menu')
                if menu_path:
                    update_menu(widget.nametowidget(menu_path))
            except Exception:
                pass

            try:
                for child in widget.winfo_children():
                    update_widget(child)
            except Exception:
                pass

        update_widget(self.main)
        for dialog in (self.__dict__.get(name) for name in self.__dict__):
            dialog_widget=getattr(dialog,'widget',None)
            if dialog_widget is not None:
                update_widget(dialog_widget)
            dialog_message=getattr(dialog,'message',None)
            if isinstance(dialog_message,str):
                try:
                    dialog.message=translate_text(dialog_message)
                except Exception:
                    pass
            for attribute in (
                'copy_message_title',
                'copy_message_text',
                'empty_name_message',
            ):
                attribute_value=getattr(dialog,attribute,None)
                if isinstance(attribute_value,str):
                    try:
                        setattr(dialog,attribute,translate_text(attribute_value))
                    except Exception:
                        pass
        for value in self.__dict__.values():
            if isinstance(value,Menu):
                update_menu(value)

        for key,message in tuple(self.tooltip_message.items()):
            self.tooltip_message[key]=translate_text(message)
        translated_tooltips={}
        translated_tooltip_types={}
        for (widget,message),is_info in tuple(self.type_info_or_help.items()):
            translated_message=translate_text(message)
            translated_tooltips[widget]=translated_message
            translated_tooltip_types[widget,translated_message]=is_info
        self.widget_tooltip_text.update(translated_tooltips)
        self.type_info_or_help=translated_tooltip_types
        if hasattr(self,'search_toolbar_tooltip_default'):
            self.search_toolbar_tooltip_default=translate_text(self.search_toolbar_tooltip_default)
        self.refresh_dialog_layouts()
    def settings_language_preview(self,event=None):
        selected_language=self.lang_var.get()
        if selected_language not in langs.lang_dict:
            return
        current_language=langs.lang_id
        if selected_language==current_language:
            return
        langs.set(selected_language)
        self.translate_existing_ui(current_language,selected_language)
    def settings_theme_preview(self,event=None):
        selected_theme=self.theme_var.get()
        if selected_theme not in self.themes_combos:
            return
        try:
            if selected_theme!=self.current_theme_label:
                self.apply_theme(selected_theme)
        except Exception as e:
            print('cannot preview theme')
            print(e)
            self.theme_var.set(self.current_theme_label)
    def settings_cancel(self):
        original_language=getattr(self,'settings_language_original',self.cfg_get(CFG_LANG))
        if original_language in langs.lang_dict and original_language!=langs.lang_id:
            active_language=langs.lang_id
            langs.set(original_language)
            self.translate_existing_ui(active_language,original_language)
        self.lang_var.set(original_language)
        original_theme=getattr(self,'settings_theme_original',self.cfg_get(CFG_THEME))
        if original_theme in self.themes_combos and original_theme!=self.current_theme_label:
            self.apply_theme(original_theme)
        self.theme_var.set(original_theme)
        original_columns=getattr(
            self,
            'settings_column_visibility_original',
            tuple(
                self.cfg.get(key)
                for _column,key,_variable in self.main_tree_column_options
            ),
        )
        for original_value,(_column,_key,variable) in zip(
            original_columns,
            self.main_tree_column_options,
        ):
            variable.set(original_value)
        self.settings_columns_preview()
        self.search_results_column_size_var.set(
            self.cfg.get(CFG_KEY_SEARCH_RESULTS_COLUMN_SIZE)
        )
        self.search_results_column_time_var.set(
            self.cfg.get(CFG_KEY_SEARCH_RESULTS_COLUMN_TIME)
        )
        self.settings_results_columns_preview()
        self.settings_dialog.hide(True)
    def update_main_column_width(self):
        tree=self.tree

        width = tree.winfo_width()

        for col in tree['displaycolumns']:
            width-=tree.column(col)['width']

        tree.column('#0', width=max(tree.column('#0')['minwidth'],width))
    @staticmethod
    def theme_variant_name(style,theme_name):
        variant_name=f'librer_{theme_name}'
        if variant_name not in style.theme_names():
            style.theme_create(variant_name,parent=theme_name)
        return variant_name
    def remove_treeview_layout_border(self):
        style = self.ttk_style

        def without_border(layout):
            adjusted_layout=[]
            for element,options in layout:
                adjusted_options=options.copy()
                if 'border' in adjusted_options:
                    adjusted_options['border']=0
                if children:=adjusted_options.get('children'):
                    adjusted_options['children']=without_border(children)
                adjusted_layout.append((element,adjusted_options))
            return adjusted_layout

        style.layout('Treeview',without_border(style.layout('Treeview')))
    def theme_background_color(self,style):
        candidates=[]
        for style_name in ('TFrame','TLabel','TButton','.'):
            try:
                candidates.append(style.lookup(style_name,'background'))
            except Exception:
                continue
        try:
            candidates.append(self.main.cget('background'))
        except Exception:
            pass
        candidates.append('#d9d9d9')
        for color in candidates:
            if not color:
                continue
            try:
                self.main.winfo_rgb(color)
            except Exception:
                continue
            return color
        return '#d9d9d9'
    def apply_theme(self,theme_label):
        theme_name,black_theme=self.themes_combos[theme_label]
        style=self.ttk_style
        old_bg_color=self.bg_color
        old_bg_content=self.bg_content
        old_fg_content=self.fg_content

        self.active_ttk_theme=self.theme_variant_name(style,theme_name)
        style.theme_use(self.active_ttk_theme)
        self.remove_treeview_layout_border()
        self.bg_color=self.theme_background_color(style)
        tree_heading_font=style.lookup('Treeview','font') or 'TkDefaultFont'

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

        style.configure('TButton',anchor='center',background=self.bg_color,foreground='black',font='TkDefaultFont',padding=(4,1),borderwidth=1)
        style.map('TButton',background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)],relief=[('disabled','flat'),('','raised')],foreground=[('disabled','gray'),('!disabled','black')])
        style.configure('Toolbutton',background=self.bg_color,foreground='black',font='TkDefaultFont',padding=1)
        style.map('Toolbutton',background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)],foreground=[('disabled','gray'),('!disabled','black')])
        style.configure('TCheckbutton',background=self.bg_color,foreground='black',font='TkDefaultFont',anchor='center',padding=(4,0,4,0))
        style.map('TCheckbutton',background=[('disabled',self.bg_color),('active',self.bg_color),('',self.bg_color)],indicatorbackground=[('disabled',self.bg_color),('','white')],indicatorforeground=[('disabled','darkgray'),('','black')],relief=[('disabled','flat'),('','sunken')],foreground=[('disabled','gray'),('!disabled','black')])
        style.configure('TRadiobutton',background=self.bg_color)
        style.configure('TMenubutton',background=self.bg_color,foreground='black')
        style.map('TMenubutton',background=[('disabled',self.bg_color),('pressed',self.bg_color),('active',self.bg_color),('',self.bg_color)])
        style.map('TMenubutton',foreground=[('disabled','gray'),('!disabled','black')])
        style.map('TEntry',foreground=[('disabled','darkgray'),('','black')],relief=[('disabled','flat'),('','sunken')],borderwidth=[('disabled',0),('',2)],fieldbackground=[('disabled',self.bg_color),('','white')])
        style.map('Treeview.Heading',relief=[('','raised')])
        style.configure('Treeview',rowheight=self.rowhight,fieldbackground=self.bg_content,background=self.bg_color,borderwidth=0,foreground=self.fg_content)
        style.configure('TScale',background=self.bg_color)
        style.configure('TScale.slider',background=self.bg_color)
        style.configure('TScale.Horizontal.TScale',background=self.bg_color)
        style.map('Treeview',background=[('focus',bg_focus),('selected',bg_sel),('',self.bg_content)])
        style.configure('TCombobox',font='TkDefaultFont',padding=(3,1))
        try:
            style.element_create('Treeheading.border','from','default')
        except Exception:
            pass
        try:
            style.layout('Treeview.Heading',[
                ('Treeheading.cell',{'sticky':'nswe'}),
                ('Treeheading.border',{'sticky':'nswe','children':[
                    ('Treeheading.padding',{'sticky':'nswe','children':[
                        ('Treeheading.image',{'side':'right','sticky':''}),
                        ('Treeheading.text',{'sticky':'we'}),
                    ]}),
                ]}),
            ])
        except Exception:
            pass
        style.configure('Treeview.Heading',background=self.bg_color,foreground='black',relief='groove',font=tree_heading_font,padding=(4,2))
        style.map('Treeview.Heading',relief=[('active','raised'),('pressed','sunken')])
        style.configure('Treeview',background=self.bg_color,relief='flat',borderwidth=0)

        def refresh_widget_colors(widget):
            is_ttk_widget=type(widget).__module__.endswith('.ttk')
            if not is_ttk_widget:
                for option in ('background','bg'):
                    try:
                        current_color=widget.cget(option)
                    except Exception:
                        continue
                    if current_color==old_bg_content:
                        new_color=self.bg_content
                    elif current_color==old_bg_color:
                        new_color=self.bg_color
                    else:
                        continue
                    try:
                        widget.configure(**{option:new_color})
                    except Exception:
                        pass
                    break

                for option in ('foreground','fg'):
                    try:
                        if widget.cget(option)==old_fg_content:
                            widget.configure(**{option:self.fg_content})
                            break
                    except Exception:
                        continue

            try:
                children=widget.winfo_children()
            except Exception:
                children=()
            for child in children:
                refresh_widget_colors(child)

        refresh_widget_colors(self.main)
        for menu_button in (getattr(self,'file_button',None),getattr(self,'help_button',None)):
            if menu_button is not None:
                try:
                    menu_button.configure(
                        bg=self.bg_color, activebackground=self.bg_color,
                        fg='black', activeforeground='black',
                    )
                except Exception:
                    pass
        for menu in (getattr(self,'file_cascade',None),getattr(self,'help_cascade',None)):
            if menu is not None:
                try:
                    menu.configure(
                        bg=self.bg_color, fg='black',
                        activebackground=self.bg_color,
                        activeforeground='black',
                    )
                except Exception:
                    pass
        for value in self.__dict__.values():
            if getattr(value,'bg_color',None)==old_bg_color:
                value.bg_color=self.bg_color

        self.tree.tag_configure(self.RECORD_RAW,foreground=self.col_record_raw)
        self.tree.tag_configure(self.RECORD,foreground=self.col_record)
        self.tree.tag_configure(self.FOUND,foreground=self.col_found)
        self.current_theme_label=theme_label
        self.refresh_dialog_layouts()
    def settings_ok(self):
        selected_language=self.lang_var.get()
        if selected_language in langs.lang_dict and selected_language!=langs.lang_id:
            self.settings_language_preview()
        self.settings_columns_preview()
        if self.cfg_get(CFG_LANG)!=selected_language:
            self.cfg.set(CFG_LANG,selected_language)

        if self.cfg_get(CFG_THEME)!=self.theme_var.get():
            selected_theme=self.theme_var.get()
            self.apply_theme(selected_theme)
            self.cfg.set(CFG_THEME,selected_theme)

        if self.cfg_get(CFG_EXCLUDE)!=self.exclude_var.get():
            self.cfg.set(CFG_EXCLUDE,self.exclude_var.get())

        if self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_HELP)!=self.show_tooltips_help_var.get():
            self.cfg.set(CFG_KEY_SHOW_TOOLTIPS_HELP,self.show_tooltips_help_var.get())

        if self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_INFO)!=self.show_tooltips_info_var.get():
            self.cfg.set(CFG_KEY_SHOW_TOOLTIPS_INFO,self.show_tooltips_info_var.get())

        if self.cfg.get(CFG_KEY_groups_collapse)!=self.groups_collapsed_var.get():
            self.cfg.set(CFG_KEY_groups_collapse,self.groups_collapsed_var.get())

        if self.cfg.get(CFG_KEY_include_hidden)!=self.scan_hidden_var.get():
            self.cfg.set(CFG_KEY_include_hidden,self.scan_hidden_var.get())

        if self.cfg.get(CFG_KEY_DEFAULT_COMPRESSION_LEVEL)!=self.default_compression_var.get():
            self.cfg.set(CFG_KEY_DEFAULT_COMPRESSION_LEVEL,self.default_compression_var.get())

        if self.cfg.get(CFG_KEY_MAX_SUBPROCESSES)!=self.max_subprocesses_var.get():
            self.cfg.set(CFG_KEY_MAX_SUBPROCESSES,self.max_subprocesses_var.get())

        if self.cfg.get(CFG_KEY_check_duplicate_path)!=self.check_duplicate_path_var.get():
            self.cfg.set(CFG_KEY_check_duplicate_path,self.check_duplicate_path_var.get())

        for _column,key,variable in self.main_tree_column_options:
            if self.cfg.get(key)!=variable.get():
                self.cfg.set(key,variable.get())

        if self.cfg.get(CFG_KEY_SELECT_SEARCH_RESULT)!=self.select_first_search_result_var.get():
            self.cfg.set(CFG_KEY_SELECT_SEARCH_RESULT,self.select_first_search_result_var.get())

        if self.cfg.get(CFG_KEY_after_action)!=self.search_after_action_var.get():
            self.cfg.set(CFG_KEY_after_action,self.search_after_action_var.get())

        if self.cfg.get(CFG_KEY_expand_search_results)!=self.expand_search_results_var.get():
            self.cfg.set(CFG_KEY_expand_search_results,self.expand_search_results_var.get())

        self.cfg.write()
        self.settings_dialog.hide(True)
    @restore_status_line
    @block
    def get_search_dialog(self):
        if not self.search_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.search_dialog=GenericDialog(
                self.main,self.main_icon_tuple,self.bg_color,STR('Search records'),
                min_width=720,min_height=620,geometry_key='search_dialog',modal=False,
            )
            self.search_dialog.visibility_changed=lambda visible: self.save_modeless_dialog_visibility(
                CFG_KEY_SHOW_SEARCH_DIALOG,
                visible,
            )
            self.search_dialog.widget.protocol('WM_DELETE_WINDOW',self.close_search_dialog)

            #self.search_size_use_var = BooleanVar()
            self.search_filename_search_kind_var = StringVar()
            self.search_cd_search_kind_var = StringVar()

            self.search_range_all = BooleanVar()
            self.search_type_folders_var = BooleanVar()
            self.search_type_files_var = BooleanVar()

            self.search_size_min_var = StringVar()
            self.search_size_max_var = StringVar()

            self.search_modtime_min_var = StringVar()
            self.search_modtime_max_var = StringVar()

            self.search_name_regexp_var = StringVar()
            self.search_name_glob_var = StringVar()
            self.search_name_fuzz_var = StringVar()

            self.search_name_case_sens_var = BooleanVar()
            self.search_name_fuzzy_threshold = StringVar()

            self.search_cd_regexp_var = StringVar()
            self.search_cd_glob_var = StringVar()
            self.search_cd_fuzz_var = StringVar()

            self.search_cd_case_sens_var = BooleanVar()
            self.search_cd_fuzzy_threshold = StringVar()
            ##############

            def ver_number(var):
                temp=str_to_bytes(var)

                if temp>0:
                    return var

                return ''

            try:
                self.search_range_all.set(self.cfg.get(CFG_KEY_search_range_all))
            except Exception as d1:
                print(d1)

            try:
                self.search_type_folders_var.set(self.cfg.get(CFG_KEY_SEARCH_TYPE_FOLDERS))
                self.search_type_files_var.set(self.cfg.get(CFG_KEY_SEARCH_TYPE_FILES))
            except Exception as d2:
                print(d2)

            self.search_cd_search_kind_var.set(self.cfg.get(CFG_KEY_search_cd_search_kind))
            self.search_filename_search_kind_var.set(self.cfg.get(CFG_KEY_search_filename_search_kind))

            self.search_size_min_var.set(ver_number(self.cfg.get(CFG_KEY_search_size_min)))
            self.search_size_max_var.set(ver_number(self.cfg.get(CFG_KEY_search_size_max)))

            self.search_modtime_min_var.set(self.cfg.get(CFG_KEY_search_modtime_min))
            self.search_modtime_max_var.set(self.cfg.get(CFG_KEY_search_modtime_max))

            self.search_name_regexp_var.set(self.cfg.get(CFG_KEY_search_name_regexp))
            self.search_name_glob_var.set(self.cfg.get(CFG_KEY_search_name_glob))
            self.search_name_fuzz_var.set(self.cfg.get(CFG_KEY_search_name_fuzz))
            self.search_name_case_sens_var.set(self.cfg.get(CFG_KEY_search_name_case_sens))

            self.search_cd_regexp_var.set(self.cfg.get(CFG_KEY_search_cd_regexp))
            self.search_cd_glob_var.set(self.cfg.get(CFG_KEY_search_cd_glob))
            self.search_cd_fuzz_var.set(self.cfg.get(CFG_KEY_search_cd_fuzz))
            self.search_cd_case_sens_var.set(self.cfg.get(CFG_KEY_search_cd_case_sens))

            self.search_name_fuzzy_threshold.set(self.cfg.get(CFG_KEY_SEARCH_FILENAME_FUZZY_THRESHOLD))
            self.search_cd_fuzzy_threshold.set(self.cfg.get(CFG_KEY_SEARCH_CD_FUZZY_THRESHOLD))

            ##############

            self.search_dialog.search_scroll_frame=SFrame(
                self.search_dialog.area_main,
                bg=self.bg_color,
            )
            self.search_dialog.search_scroll_frame.grid(
                row=0,
                column=0,
                sticky='nsew',
            )
            self.search_dialog.area_main.grid_rowconfigure(0,weight=1)
            self.search_dialog.area_main.grid_columnconfigure(0,weight=1)
            sfdma=self.search_dialog.search_scroll_frame.frame()

            (search_range_frame := LabelFrame(sfdma,text=STR('Search range'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=0,column=0,sticky='news',padx=2,pady=2)
            self.search_range_cb1 = Radiobutton(search_range_frame,text=' ' + STR('Selected record / group'),variable=self.search_range_all,value=False,command=self.search_parameters_changed)
            self.search_range_cb1.grid(row=0, column=0, sticky='news',padx=2,pady=2)

            search_range_cb2 = Radiobutton(search_range_frame,text=' ' + STR('All records'),variable=self.search_range_all,value=True,command=self.search_parameters_changed)
            search_range_cb2.grid(row=0, column=1, sticky='news',padx=2,pady=2)

            search_range_frame.grid_columnconfigure( 0, weight=1)
            search_range_frame.grid_columnconfigure( 1, weight=1)

            (type_frame := LabelFrame(sfdma,text=STR('Kind'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=1,column=0,sticky='news',padx=2,pady=2)
            self.search_type_folders_cb = Checkbutton(type_frame,text=' ' + STR('Folders'),variable=self.search_type_folders_var,command=lambda : self.search_parameters_changed('folders'))
            self.search_type_folders_cb.grid(row=0, column=0, sticky='news',padx=2,pady=2)

            search_type_files_cb = Checkbutton(type_frame,text=' ' + STR('Files'),variable=self.search_type_files_var,command=lambda : self.search_parameters_changed('files'))
            search_type_files_cb.grid(row=1, column=0, sticky='news',padx=2,pady=2)

            type_frame.grid_columnconfigure( 0, weight=1)

            (search_filename_frame := LabelFrame(sfdma,text=STR('Path'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=2,column=0,sticky='news',padx=2,pady=2)

            r_dont = Radiobutton(search_filename_frame,text= ' ' + STR("Don't use this criterion"),variable=self.search_filename_search_kind_var,value='dont',command=self.search_parameters_changed,width=30)
            r_dont.grid(row=0, column=0, sticky='news',padx=2,pady=2)

            #Radiobutton(search_filename_frame,text="files with error on access",variable=self.search_filename_search_kind_var,value='error',command=self.search_parameters_changed)
            #.grid(row=1, column=0, sticky='news',padx=4,pady=4)

            regexp_radio_name=Radiobutton(search_filename_frame,text=' ' + STR("By regular expression"),variable=self.search_filename_search_kind_var,value='regexp',command=self.search_parameters_changed)
            regexp_radio_name.grid(row=2, column=0, sticky='news',padx=2,pady=2)

            glob_radio_name=Radiobutton(search_filename_frame,text=' ' + STR("By glob pattern"),variable=self.search_filename_search_kind_var,value='glob',command=self.search_parameters_changed)
            glob_radio_name.grid(row=3, column=0, sticky='news',padx=2,pady=2)

            fuzzy_radio_name=Radiobutton(search_filename_frame,text=' ' + STR("By fuzzy match"),variable=self.search_filename_search_kind_var,value='fuzzy',command=self.search_parameters_changed)
            fuzzy_radio_name.grid(row=4, column=0, sticky='news',padx=2,pady=2)

            regexp_tooltip = STR("Regular expression") + "\n"
            regexp_tooltip_name = STR('Checked on the file or folder name.')
            regexp_tooltip_cd = STR('Checked on the entire Custom Data of a file.')

            glob_tooltip = STR('GLOB_TOOLTIP')
            glob_tooltip_name = STR('Checked on the file or folder name.')
            glob_tooltip_cd = STR('Checked on the entire Custom Data of a file.')

            fuzzy_tooltip = STR('FUZZY_TOOLTIP')
            fuzzy_tooltip_name = STR('based on the file or folder name.')
            fuzzy_tooltip_cd = STR('based on the entire Custom Data of a file.')

            self.search_filename_regexp_entry = Entry(search_filename_frame,textvariable=self.search_name_regexp_var,validate="key")
            self.search_filename_glob_entry = Entry(search_filename_frame,textvariable=self.search_name_glob_var,validate="key")
            self.search_filename_fuzz_entry = Entry(search_filename_frame,textvariable=self.search_name_fuzz_var,validate="key")

            self.search_filename_regexp_entry.bind("<KeyRelease>", self.search_parameter_keypress)
            self.search_filename_glob_entry.bind("<KeyRelease>", self.search_parameter_keypress)
            self.search_filename_fuzz_entry.bind("<KeyRelease>", self.search_parameter_keypress)

            self.search_filename_regexp_entry.grid(row=2, column=1, sticky='we',padx=2,pady=2)
            self.search_filename_glob_entry.grid(row=3, column=1, sticky='we',padx=2,pady=2)
            self.search_filename_fuzz_entry.grid(row=4, column=1, sticky='we',padx=2,pady=2)

            self.search_filename_case_sens_cb = Checkbutton(search_filename_frame,text=' ' + STR('Case sensitive'),variable=self.search_name_case_sens_var,command=self.search_parameters_changed)
            self.search_filename_case_sens_cb.grid(row=3, column=2, sticky='wens',padx=2,pady=2,columnspan=2)

            self.search_filename_fuzzy_threshold_lab = Label(search_filename_frame,text=' ' + STR('Threshold:'),bg=self.bg_color,anchor='e')
            self.search_filename_fuzzy_threshold_entry = Entry(search_filename_frame,textvariable=self.search_name_fuzzy_threshold)
            self.search_filename_fuzzy_threshold_lab.grid(row=4, column=2, sticky='wens',padx=2,pady=2)
            self.search_filename_fuzzy_threshold_entry.grid(row=4, column=3, sticky='wens',padx=2,pady=2)

            self.search_filename_fuzzy_threshold_entry.bind("<KeyRelease>", self.search_parameter_keypress)

            self.widget_tooltip(regexp_radio_name,regexp_tooltip + regexp_tooltip_name)
            self.widget_tooltip(self.search_filename_regexp_entry,regexp_tooltip + regexp_tooltip_name)
            self.widget_tooltip(glob_radio_name,glob_tooltip + glob_tooltip_name)
            self.widget_tooltip(self.search_filename_glob_entry,glob_tooltip + glob_tooltip_name)

            self.widget_tooltip(fuzzy_radio_name,fuzzy_tooltip + fuzzy_tooltip_name)
            self.widget_tooltip(self.search_filename_fuzz_entry,fuzzy_tooltip + fuzzy_tooltip_name)
            self.widget_tooltip(self.search_filename_fuzzy_threshold_entry,fuzzy_tooltip + fuzzy_tooltip_name)

            search_filename_frame.grid_columnconfigure( 1, weight=1)

            (search_cd_frame := LabelFrame(sfdma,text=STR('Custom Data'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=3,column=0,sticky='news',padx=2,pady=2)

            r_dont2 = Radiobutton(search_cd_frame,text=' ' + STR("Don't use this criterion"),variable=self.search_cd_search_kind_var,value='dont',command=self.search_parameters_changed,width=30)
            r_dont2.grid(row=0, column=0, sticky='news',padx=2,pady=2)

            r_without = Radiobutton(search_cd_frame,text=' ' + STR("No Custom Data"),variable=self.search_cd_search_kind_var,value='without',command=self.search_parameters_changed)
            r_without.grid(row=1, column=0, sticky='news',padx=2,pady=2)

            r_correct = Radiobutton(search_cd_frame,text=' ' + STR("Any correct Custom Data"),variable=self.search_cd_search_kind_var,value='any',command=self.search_parameters_changed)
            r_correct.grid(row=2, column=0, sticky='news',padx=2,pady=2)

            r_error = Radiobutton(search_cd_frame,text=' ' + STR("Error on CD extraction"),variable=self.search_cd_search_kind_var,value='error',command=self.search_parameters_changed)
            r_error.grid(row=3, column=0, sticky='news',padx=2,pady=2)

            r_error_empty = Radiobutton(search_cd_frame,text=' ' + STR("No CD extracted (empty value)"),variable=self.search_cd_search_kind_var,value='empty',command=self.search_parameters_changed)
            r_error_empty.grid(row=4, column=0, sticky='news',padx=2,pady=2)

            r_error_empty = Radiobutton(search_cd_frame,text=' ' + STR("CD extraction aborted"),variable=self.search_cd_search_kind_var,value='aborted',command=self.search_parameters_changed)
            r_error_empty.grid(row=5, column=0, sticky='news',padx=2,pady=2)

            regexp_radio_cd = Radiobutton(search_cd_frame,text=' ' + STR("By regular expression"),variable=self.search_cd_search_kind_var,value='regexp',command=self.search_parameters_changed)
            regexp_radio_cd.grid(row=6, column=0, sticky='news',padx=2,pady=2)

            glob_radio_cd = Radiobutton(search_cd_frame,text=' ' + STR("By glob pattern"),variable=self.search_cd_search_kind_var,value='glob',command=self.search_parameters_changed)
            glob_radio_cd.grid(row=7, column=0, sticky='news',padx=2,pady=2)

            fuzzy_radio_cd = Radiobutton(search_cd_frame,text=' ' + STR("By fuzzy match"),variable=self.search_cd_search_kind_var,value='fuzzy',command=self.search_parameters_changed)
            fuzzy_radio_cd.grid(row=8, column=0, sticky='news',padx=2,pady=2)

            self.search_cd_regexp_entry = Entry(search_cd_frame,textvariable=self.search_cd_regexp_var,validate="key")
            self.search_cd_glob_entry = Entry(search_cd_frame,textvariable=self.search_cd_glob_var,validate="key")
            self.search_cd_fuzz_entry = Entry(search_cd_frame,textvariable=self.search_cd_fuzz_var,validate="key")

            self.search_cd_regexp_entry.bind("<KeyRelease>", self.search_parameter_keypress)
            self.search_cd_glob_entry.bind("<KeyRelease>", self.search_parameter_keypress)
            self.search_cd_fuzz_entry.bind("<KeyRelease>", self.search_parameter_keypress)

            self.search_cd_regexp_entry.grid(row=6, column=1, sticky='we',padx=2,pady=2)
            self.search_cd_glob_entry.grid(row=7, column=1, sticky='we',padx=2,pady=2)
            self.search_cd_fuzz_entry.grid(row=8, column=1, sticky='we',padx=2,pady=2)

            self.cd_case_sens_cb = Checkbutton(search_cd_frame,text=' ' + STR('Case sensitive'),variable=self.search_cd_case_sens_var,command=self.search_parameters_changed)
            self.cd_case_sens_cb.grid(row=7, column=2, sticky='wens',padx=2,pady=2,columnspan=2)

            self.search_cd_fuzzy_threshold_lab = Label(search_cd_frame,text=' ' + STR('Threshold:'),bg=self.bg_color,anchor='e')
            self.search_cd_fuzzy_threshold_entry = Entry(search_cd_frame,textvariable=self.search_cd_fuzzy_threshold)
            self.search_cd_fuzzy_threshold_lab.grid(row=8, column=2, sticky='wens',padx=2,pady=2)
            self.search_cd_fuzzy_threshold_entry.grid(row=8, column=3, sticky='wens',padx=2,pady=2)

            self.search_cd_fuzzy_threshold_entry.bind("<KeyRelease>", self.search_parameter_keypress)

            self.widget_tooltip(regexp_radio_cd,regexp_tooltip + regexp_tooltip_cd)
            self.widget_tooltip(self.search_cd_regexp_entry,regexp_tooltip + regexp_tooltip_cd)
            self.widget_tooltip(glob_radio_cd,glob_tooltip + glob_tooltip_cd)
            self.widget_tooltip(self.search_cd_glob_entry,glob_tooltip + glob_tooltip_cd)

            self.widget_tooltip(fuzzy_radio_cd,fuzzy_tooltip + fuzzy_tooltip_cd)
            self.widget_tooltip(self.search_cd_fuzz_entry,fuzzy_tooltip + fuzzy_tooltip_cd)
            self.widget_tooltip(self.search_cd_fuzzy_threshold_entry,fuzzy_tooltip + fuzzy_tooltip_cd)

            search_cd_frame.grid_columnconfigure(1, weight=1)

            (search_size_frame := LabelFrame(sfdma,text=STR('File size'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=4,column=0,sticky='news',padx=2,pady=2)
            search_size_frame.grid_columnconfigure((0,1,2,3), weight=1)

            self.search_size_min_label=Label(search_size_frame,text='min: ',bg=self.bg_color,anchor='e',relief='flat',bd=2)
            self.search_size_min_label.grid(row=0, column=0, sticky='we',padx=2,pady=2)
            self.search_size_max_label=Label(search_size_frame,text='max: ',bg=self.bg_color,anchor='e',relief='flat',bd=2)
            self.search_size_max_label.grid(row=0, column=2, sticky='we',padx=2,pady=2)

            self.search_size_min_entry=Entry(search_size_frame,textvariable=self.search_size_min_var)
            self.search_size_min_entry.grid(row=0, column=1, sticky='we',padx=2,pady=2)
            self.search_size_max_entry=Entry(search_size_frame,textvariable=self.search_size_max_var)
            self.search_size_max_entry.grid(row=0, column=3, sticky='we',padx=2,pady=2)

            self.search_size_min_entry.bind("<KeyRelease>", self.search_parameter_keypress)
            self.search_size_max_entry.bind("<KeyRelease>", self.search_parameter_keypress)

            size_tooltip = STR('SIZE_TOOLTIP')
            self.widget_tooltip(self.search_size_min_entry,size_tooltip)
            self.widget_tooltip(self.search_size_min_label,size_tooltip)
            self.widget_tooltip(self.search_size_max_entry,size_tooltip)
            self.widget_tooltip(self.search_size_max_label,size_tooltip)

            (search_modtime_frame := LabelFrame(sfdma,text=STR('File last modification time'),bd=2,bg=self.bg_color,takefocus=False)).grid(row=5,column=0,sticky='news',padx=2,pady=2)
            search_modtime_frame.grid_columnconfigure((0,1,2,3), weight=1)

            self.search_modtime_min_label=Label(search_modtime_frame,text='min: ',bg=self.bg_color,anchor='e',relief='flat',bd=2)
            self.search_modtime_min_label.grid(row=0, column=0, sticky='we',padx=2,pady=2)
            self.search_modtime_max_label=Label(search_modtime_frame,text='max: ',bg=self.bg_color,anchor='e',relief='flat',bd=2)
            self.search_modtime_max_label.grid(row=0, column=2, sticky='we',padx=2,pady=2)

            self.search_modtime_min_entry=Entry(search_modtime_frame,textvariable=self.search_modtime_min_var)
            self.search_modtime_min_entry.grid(row=0, column=1, sticky='we',padx=2,pady=2)
            self.search_modtime_max_entry=Entry(search_modtime_frame,textvariable=self.search_modtime_max_var)
            self.search_modtime_max_entry.grid(row=0, column=3, sticky='we',padx=2,pady=2)

            self.search_modtime_min_entry.bind("<KeyRelease>", self.search_parameter_keypress)
            self.search_modtime_max_entry.bind("<KeyRelease>", self.search_parameter_keypress)

            time_toltip = STR('TIME_TOOLTIP')
            self.widget_tooltip(self.search_modtime_min_entry,time_toltip)
            self.widget_tooltip(self.search_modtime_min_label,time_toltip)
            self.widget_tooltip(self.search_modtime_max_entry,time_toltip)
            self.widget_tooltip(self.search_modtime_max_label,time_toltip)

            self.search_butt = Button(
                self.search_dialog.area_buttons,
                image=self.ico_search,
                text=STR('Search'),
                compound='left',
                style='Icon.TButton',
                padding=(8,2),
                command=self.run_search,
            )
            self.search_dialog.area_buttons.grid_columnconfigure(
                0,
                weight=1,
                uniform='search_actions',
            )
            self.search_dialog.area_buttons.grid_columnconfigure(
                1,
                weight=1,
                uniform='search_actions',
            )
            self.search_butt.grid(
                row=0,
                column=0,
                sticky='ew',
                padx=(5,2),
                pady=(2,10),
            )
            self.widget_tooltip(self.search_butt,STR('Search'))
            self.search_dialog.default_action=self.search_butt.invoke
            self.search_show_butt = Button(
                self.search_dialog.area_buttons,
                image=self.ico.get('show',self.ico_open),
                text=STR('Show results'),
                compound='left',
                style='Icon.TButton',
                padding=2,
                command=self.show_search_results,
            )
            self.search_show_butt.grid(
                row=0,
                column=1,
                sticky='ew',
                padx=(2,5),
                pady=(2,10),
            )
            self.widget_tooltip(self.search_show_butt,STR('Show results'))

            sfdma.grid_rowconfigure(6, weight=1)
            sfdma.grid_columnconfigure(0, weight=1)

            self.info_dialog_on_search = LabelDialog(self.search_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.info_dialog_on_search.geometry_key='info_search'
            self.text_dialog_on_search = TextDialogInfo(self.search_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget: self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.text_dialog_on_search.geometry_key='text_search'

            self.fix_text_dialog(self.text_dialog_on_search)

            self.results_on_search = LabelDialogQuestion(self.search_dialog.widget,self.main_icon_tuple,self.bg_color,pre_show=lambda new_widget : self.pre_show(on_main_window_dialog=False,new_widget=new_widget),post_close=lambda : self.post_close(on_main_window_dialog=False))
            self.results_on_search.geometry_key='results_search'

            self.results_on_search.cancel_button.configure(text=STR('Close'),width=20)

            self.results_on_search.ok_button.pack_forget()

            self.search_dialog_created = True

        return self.search_dialog
    @restore_status_line

    def get_search_results_dialog(self):
        if not self.search_results_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.search_results_dialog=GenericDialog(
                self.main,self.main_icon_tuple,self.bg_color,STR('Search results'),
                min_width=400,min_height=300,geometry_key='search_results',modal=False,
            )
            self.search_results_dialog.visibility_changed=lambda visible: self.save_modeless_dialog_visibility(
                CFG_KEY_SHOW_SEARCH_RESULTS_DIALOG,
                visible,
            )
            self.search_results_dialog.widget.protocol(
                'WM_DELETE_WINDOW',self.close_search_results_dialog,
            )
            #self.search_dialog.widget

            self.search_results_dialog.do_command_after_show = self.search_results_dialog_post_show

            treeframe=Frame(self.search_results_dialog.area_main)
            treeframe.grid(row=0,column=0,sticky='news')

            buttonsframe=self.search_results_dialog.area_mark
            self.search_results_dialog.area_dummy.grid_remove()

            results_tree = self.results_tree = Treeview(treeframe,takefocus=True,show=('tree','headings') )
            results_tree.pack(side='left',fill='both',expand=1)

            results_tree["columns"]=('data','size','size_h','ctime','ctime_h','index')
            results_tree["displaycolumns"]=tuple(
                column
                for column,key in (
                    ('size_h',CFG_KEY_SEARCH_RESULTS_COLUMN_SIZE),
                    ('ctime_h',CFG_KEY_SEARCH_RESULTS_COLUMN_TIME),
                )
                if self.cfg.get(key)
            )

            #results_tree["columns"]=('data','record','opened','path','size','size_h','ctime','ctime_h','kind')

            results_tree.heading('#0',text=STR('Name'),anchor='n')
            results_tree.heading('size_h',text=STR('Size'),anchor='n')
            results_tree.heading('ctime_h',text=STR('Time'),anchor='n')

            results_tree.column('#0', width=120, minwidth=100, stretch='yes')

            results_tree.column('size_h', width=120, minwidth=120, stretch='no',anchor='e')
            results_tree.column('ctime_h', width=160, minwidth=120, stretch='no',anchor='e')
            results_tree.bind(
                '<Configure>',
                lambda _event: self.fit_search_results_columns(),
                add='+',
            )

            results_tree.bind('<ButtonPress-1>', self.tree_on_mouse_button_press_search_results)
            results_tree.bind('<Double-Button-1>', self.double_left_button_results_tree)

            self.REAL_SORT_COLUMN_INDEX_RESULTS={
                display_column:self.results_tree['columns'].index(
                    self.REAL_SORT_COLUMN[display_column]
                )
                for display_column in ('#0','size_h','ctime_h')
            }

            results_tree_yview = results_tree.yview
            self.results_tree_scrollbar = Scrollbar(treeframe, orient='vertical', command=results_tree_yview,takefocus=False)

            results_tree.configure(yscrollcommand=self.results_tree_scrollbar_set)

            self.search_results_dialog.focus=results_tree
            self.search_results_dialog.default_action=self.return_results_tree

            self.results_tree_scrollbar.pack(side='right',fill='y',expand=0)

            self.search_results_dialog.area_main.grid_rowconfigure(0,weight=1)

            self.results_clear_button=Button(
                buttonsframe,
                image=self.ico['delete'],
                style='Icon.TButton',
                padding=2,
                command=self.clear_search_results_dialog,
            )
            self.results_clear_button.pack(side='left',anchor='n',padx=2,pady=2)
            self.widget_tooltip(self.results_clear_button,STR('Clear results'))
            self.results_save_button=Button(
                buttonsframe,
                image=self.ico_save,
                style='Icon.TButton',
                padding=2,
                command=self.save_search_results,
            )
            self.results_save_button.pack(side='left',anchor='n',padx=2,pady=2)
            self.widget_tooltip(self.results_save_button,STR('Save results'))

            self.search_results_dialog.info_label=Label(self.search_results_dialog.area_main,text='',anchor='w',relief='ridge')
            self.search_results_dialog.info_label.grid(row=1,column=0,sticky='news',padx=4,pady=(4,2))

            self.search_results_dialog.area_main.grid_rowconfigure(0, weight=1)

            self.search_results_dialog_created = True

        return self.search_results_dialog
    def search_results_dialog_post_show(self):
        self.results_tree.focus_set()
        self.fit_search_results_columns()
    def fit_search_results_columns(self):
        if not self.search_results_dialog_created:
            return

        tree=self.results_tree
        available_width=tree.winfo_width()-4
        if available_width<=0:
            return

        base_widths={'size_h':120,'ctime_h':160}
        minimum_widths={'size_h':70,'ctime_h':90}
        visible_columns=tuple(tree['displaycolumns'])
        requested_width=sum(
            base_widths[column]
            for column in visible_columns
            if column in base_widths
        )
        name_min_width=min(100,available_width)
        optional_space=max(0,available_width-name_min_width)
        width_scale=min(1,optional_space/requested_width) if requested_width else 1

        visible_width=0
        for column in visible_columns:
            if column not in base_widths:
                continue
            width=int(base_widths[column]*width_scale)
            width=min(width,optional_space-visible_width)
            tree.column(
                column,
                width=width,
                minwidth=min(minimum_widths[column],width),
            )
            visible_width+=width

        name_width=max(1,available_width-visible_width)
        tree.column(
            '#0',
            width=name_width,
            minwidth=min(100,name_width),
        )
    def clear_search_results_dialog(self):
        if self.search_in_progress or self.block_processing_stack:
            return
        self.clear_search_results()
        self._show_search_results()
    def close_search_results_dialog(self):
        dialog = getattr(self, 'search_results_dialog', None)
        if dialog is not None:
            if self.search_in_progress:
                self._search_results_dialog_close_requested=True
            self.save_search_dialog_configuration(write=True)
            dialog.hide()
    def _about_animation_colors(self):
        if self.fg_content == 'white':
            return ('#F2C14E', '#73C8A9', '#77A6F7', '#D98BC3', '#F08A5D')
        return ('#A56800', '#34785C', '#386CB0', '#A64D7A', '#B84F24')
    def _stop_about_animation(self):
        job = getattr(self, 'about_animation_job', None)
        if job is not None:
            try:
                self.about_dialog.widget.after_cancel(job)
            except Exception:
                pass
            self.about_animation_job = None
    def _start_about_animation(self):
        self._stop_about_animation()
        self.about_animation_step = 0
        self.about_animation_from = (184, 115, 51)
        self.about_animation_to = random.choice(self._about_animation_colors())

        def animate():
            dialog = self.about_dialog.widget
            if not dialog.winfo_exists():
                self.about_animation_job = None
                return

            steps_per_transition = 40
            step = self.about_animation_step
            if step >= steps_per_transition:
                previous = self.about_animation_to.lstrip('#')
                self.about_animation_from = tuple(
                    int(previous[index:index + 2], 16) for index in (0, 2, 4)
                )
                self.about_animation_to = random.choice(self._about_animation_colors())
                self.about_animation_step = step = 0

            progress = step / steps_per_transition
            eased_progress = progress * progress * (3 - 2 * progress)
            target = self.about_animation_to.lstrip('#')
            target_rgb = tuple(int(target[index:index + 2], 16) for index in (0, 2, 4))
            color = '#{:02x}{:02x}{:02x}'.format(*(
                round(start + (end - start) * eased_progress)
                for start, end in zip(self.about_animation_from, target_rgb)
            ))
            try:
                for tag in self.about_star_tags:
                    self.about_star_label.tag_configure(tag, foreground=color)
                self.about_animation_step += 1
                self.about_animation_job = dialog.after(40, animate)
            except Exception:
                self.about_animation_job = None

        animate()

    @restore_status_line
    @block
    def get_about_dialog(self):
        if not self.about_dialog_created:
            self.status(STR("Creating dialog ..."))

            self.about_dialog=GenericDialog(
                self.main,
                self.main_icon_tuple,
                self.bg_color,
                '',
                pre_show=self.pre_show,
                post_close=self.post_close,
                min_width=640,
                min_height=560,
            )
            self.about_dialog.geometry_key='about'
            self.about_dialog.default_action=self.about_dialog.hide

            original_pre_show = self.about_dialog.pre_show
            original_post_close = self.about_dialog.post_close

            def about_pre_show(new_widget):
                if original_pre_show:
                    original_pre_show(new_widget=new_widget)
                self._start_about_animation()

            def about_post_close():
                self._stop_about_animation()
                if original_post_close:
                    original_post_close()

            self.about_dialog.pre_show = about_pre_show
            self.about_dialog.post_close = about_post_close

            frame = LabelFrame(self.about_dialog.area_main,text='',bd=2,bg=self.bg_color,takefocus=False)
            frame.grid(row=0,column=0,sticky='news',padx=4,pady=4)
            self.about_dialog.area_main.grid_rowconfigure(0, weight=1)

            star_request1 = 'If you find my projects useful'
            star_request2 = 'I would be grateful if you could leave a star'
            app_title_line=f'Librer {VER_TIMESTAMP}'
            project_link_label=HOMEPAGE.removeprefix('https://')
            text= f'{app_title_line}\n{project_link_label}\n\nPiotr Jochymek\nemail\n\n{star_request1}\n{star_request2}\n\n'
            component_versions_text=distro_info.strip('\n')
            lab2_text=component_versions_text + '\n\nData dir\nLogs dir\n\nCurrent log file\n'
            about_text = (text + lab2_text).strip('\n')
            default_font=tk_font.nametofont(
                'TkDefaultFont',
                root=self.main,
            )
            self.about_bold_font=default_font.copy()
            self.about_bold_font.configure(weight='bold')
            default_font_size=int(default_font.actual('size'))
            smaller_font_size=(
                max(1,default_font_size-2) if default_font_size>0
                else default_font_size+2 if default_font_size<0
                else -1
            )
            self.about_component_font=default_font.copy()
            self.about_component_font.configure(size=smaller_font_size)

            about_label = Text(
                frame,
                wrap='word',
                height=about_text.count('\n') + 1,
                bg=self.bg_color,
                bd=0,
                relief='flat',
                cursor='arrow',
                font='TkDefaultFont',
            )
            self.about_dialog.bind_copy_shortcuts(about_label)
            about_label.pack(expand=1,fill='both')
            about_label.insert('1.0',about_text)
            about_label.tag_add('centered','1.0','end')
            about_label.tag_configure('centered',justify='center')

            app_title_start=about_label.search(app_title_line,'1.0','end')
            if app_title_start:
                app_title_end=about_label.index(
                    f'{app_title_start}+{len(app_title_line)} chars'
                )
                about_label.tag_add('app_title',app_title_start,app_title_end)
                about_label.tag_configure('app_title',font=self.about_bold_font)

            if component_versions_text:
                component_start=about_label.index(f'1.0 + {len(text)} chars')
                component_end=about_label.index(
                    f'{component_start}+{len(component_versions_text)} chars'
                )
                about_label.tag_add('component_versions',component_start,component_end)
                about_label.tag_configure(
                    'component_versions',
                    font=self.about_component_font,
                )

            for star_line in (star_request1,star_request2):
                star_start = about_label.search(star_line,'1.0','end')
                if star_start:
                    star_end = about_label.index(f'{star_start}+{len(star_line)} chars')
                    about_label.tag_add(star_line,star_start,star_end)
                    about_label.tag_configure(
                        star_line,
                        foreground='#B87332',
                        font=self.about_bold_font,
                    )

            self.about_star_label = about_label
            self.about_star_tags = (star_request1, star_request2)

            links = (
                ('author','Piotr Jochymek','https://github.com/PJDude'),
                ('email','email','mailto:PJ.soft.dev.x@gmail.com'),
                ('project',project_link_label,HOMEPAGE),
                ('data_dir','Data dir',DATA_DIR),
                ('logs_dir','Logs dir',LOG_DIR),
                ('current_log','Current log file',log),
            )
            for tag,label,target in links:
                start = about_label.search(label,'1.0','end')
                if start:
                    end = about_label.index(f'{start}+{len(label)} chars')
                    about_label.tag_add(tag,start,end)
                    about_label.tag_configure(tag,foreground='#0645ad',underline=True)
                    about_label.tag_bind(tag,'<Button-1>',lambda event,url=target:self.system_wrapper(url))
                    about_label.tag_bind(tag,'<Enter>',lambda event:about_label.configure(cursor='hand2'))
                    about_label.tag_bind(tag,'<Leave>',lambda event:about_label.configure(cursor='arrow'))

            about_label.configure(state='disabled')

            self.about_dialog_created = True

        return self.about_dialog
    @restore_status_line
    @block
    def get_license_dialog(self):
        if not self.license_dialog_created:
            self.status(STR("Creating dialog ..."))

            try:
                self.license=Path(path_join(LIBRER_DIR,'LICENSE')).read_text(encoding='ASCII')
            except Exception as exception_0:
                l_error(exception_0)
                try:
                    self.license=Path(path_join(dirname(LIBRER_DIR),'LICENSE')).read_text(encoding='ASCII')
                except Exception as exception_2:
                    l_error(exception_2)
                    self.exit()

            self.license_dialog=GenericDialog(self.main,(self.ico_license,self.ico_license),self.bg_color,'',pre_show=self.pre_show,post_close=self.post_close,min_width=800,min_height=520)
            self.license_dialog.geometry_key='license'
            self.license_dialog.default_action=self.license_dialog.hide

            frame1 = LabelFrame(self.license_dialog.area_main,text='',bd=2,bg=self.bg_color,takefocus=False)
            frame1.grid(row=0,column=0,sticky='news',padx=4,pady=4)
            self.license_dialog.area_main.grid_rowconfigure(0, weight=1)

            lab_courier=Label(
                frame1,
                text=self.license,
                bg=self.bg_color,
                justify='center',
                font=('Courier', 10),
            )
            lab_courier.pack(expand=1,fill='both')

            self.license_dialog_created = True

        return self.license_dialog

def bind_app_globals(namespace):
    """Refresh module globals after librer.py configures runtime paths."""
    globals().update(namespace)
