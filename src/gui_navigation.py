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

"""GuiNavigation methods extracted from librer.py."""
from librer import *
from tkinter import TclError
from gui_decorators import block, block_and_log, key_press_guard, logwrapper, restore_status_line

class GuiNavigationMixin:
    _text_input_classes=frozenset({
        'Entry','TEntry','Text','Combobox','TCombobox','Spinbox','TSpinbox',
    })

    def bind_app_shortcut(self,sequence,command,ignore_text_input=False):
        def handle_shortcut(event):
            if ignore_text_input and event.widget.winfo_class() in self._text_input_classes:
                return
            if self.block_processing_stack:
                return 'break'
            command()
            return 'break'

        self.main.bind_all(sequence,handle_shortcut,add='+')

    def focusin(self):
        if self.main_locked_by_child:
            raise_window_and_keep_visible(self.main_locked_by_child)
            self.main_locked_by_child.focus_set()
        else:
            raise_window_and_keep_visible(self.main)
            self.tree.focus_set()
    def unpost(self):
        self.hide_tooltip()
        self.menubar_unpost()
        self.popup_unpost()
    def widget_leave(self):
        self.menubar_unpost()
        self.hide_tooltip()
    def motion_on_widget(self,event,message=None):
        widget = event.widget

        if self.widget_tooltip_types.get(widget,True) is False:
            allowed=self.cfg_get(CFG_KEY_SHOW_TOOLTIPS_INFO)
        else:
            allowed=self.cfg_get(CFG_KEY_SHOW_TOOLTIPS_HELP)

        if allowed:
            if message:
                self.tooltip_message[str(event.widget)]=message
            self.tooltip_show_after_widget = event.widget.after(1, self.show_tooltip_widget(event))
    def motion_on_tree(self,event):
        if not self.block_processing_stack:
            if self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_INFO):
                self.tooltip_show_after_tree = event.widget.after(1, self.show_tooltips_tree(event))
    def configure_tooltip(self,widget):
        try:
            self.tooltip_lab_configure(text=self.tooltip_message[str(widget)])
        except Exception as te:
            print(f'configure_tooltip error:{widget}:{te}')
    def adaptive_tooltip_geometry(self,event):
        x,y = self.tooltip_wm_geometry().split('+')[0].split('x')
        x_int=int(x)
        y_int=int(y)

        size_combo,x_main_off,y_main_off = self.main.wm_geometry().split('+')
        x_main_size,y_main_size = size_combo.split('x')

        x_middle = int(x_main_size)/2+int(x_main_off)
        y_middle = int(y_main_size)/2+int(y_main_off)

        if event.x_root>x_middle:
            x_mod = -x_int -20
        else:
            x_mod = 20

        if event.y_root>y_middle:
            y_mod = -y_int -5
        else:
            y_mod = 5

        self.tooltip_wm_geometry("+%d+%d" % (event.x_root + x_mod, event.y_root + y_mod))
    def show_tooltip_widget(self,event):
        self.unschedule_tooltip_widget(event)
        self.menubar_unpost()

        self.configure_tooltip(event.widget)

        self.tooltip_deiconify()

        self.adaptive_tooltip_geometry(event)
    def get_item_record(self,item):
        tree = self.tree

        current_record_name=tree.set(item,'record')

        subpath_list=[]

        while not current_record_name:
            temp_record_name = tree.set(item,'record')

            if temp_record_name:
                current_record_name=temp_record_name
                break

            values = tree.item(item,'values')
            if values:
                data=values[0]
                subpath_list.append(data)

            item=tree.parent(item)

        subpath_list.reverse()
        return (item,current_record_name,subpath_list)
    def get_selected_tree_group(self):
        tree=self.tree
        selected_items=tree.selection()
        item=selected_items[0] if selected_items else tree.focus()
        if not item:
            return None

        if tree.tag_has(self.GROUP,item):
            values=tree.item(item,'values')
            return values[0] if values else None

        record_item,_,_=self.get_item_record(item)
        record=self.item_to_record.get(record_item)
        return librer_core.get_record_group(record) if record else None
    def show_tooltips_tree(self,event):
        self.unschedule_tooltips_tree(event)
        self.menubar_unpost()

        tree = event.widget
        col=tree.identify_column(event.x)
        if col:
            colname=tree.column(col,'id')
            if tree.identify("region", event.x, event.y) == 'heading':
                if colname in self.REAL_SORT_COLUMN:
                    if self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_HELP):
                        tooltip_text=self.tree_column_tooltips.get(colname)
                        if tooltip_text:
                            self.tooltip_lab_configure(text=STR(tooltip_text))
                            self.tooltip_deiconify()
                        else:
                            self.hide_tooltip()
                else:
                    self.hide_tooltip()

            elif item := tree.identify('item', event.x, event.y):
                if col=="#0" :
                    record_item,record_name,subpath_list = self.get_item_record(item)

                    if record_item in self.item_to_record:
                        record = self.item_to_record[record_item]

                        raw_record_it_is = tree.tag_has(self.RECORD_RAW,item)
                        record_it_is = tree.tag_has(self.RECORD,item)

                        if raw_record_it_is or record_it_is:
                            self.tooltip_lab_configure(text=librer_core.record_info_alias_wrapper(record,record.txtinfo_basic + '\n\n(' + STR('Double click to show full record info') + ')') )
                        else:
                            scan_path = record.header.scan_path
                            subpath = sep + sep.join(subpath_list)

                            tooltip_list = [STR('scan path') + f' : {scan_path}']
                            tooltip_list.append(STR('subpath') + f'   : {subpath}')


                            if (
                                item in self.item_to_data_index
                                and getattr(record,'decompressed_filestructure',False)
                            ):
                                #data_tuple = self.item_to_data_index[item]

                                #(entry_name,code,size,mtime) = data_tuple[0:4]

                                data_index = self.item_to_data_index[item]
                                record_fs_names=getattr(record,'fs_names',())
                                record_fs_codes=getattr(record,'fs_codes',())
                                record_fs_sizes=getattr(record,'fs_sizes',())
                                record_fs_times=getattr(record,'fs_times',())
                                data_lengths=(
                                    len(record_fs_names),
                                    len(record_fs_codes),
                                    len(record_fs_sizes),
                                    len(record_fs_times),
                                )
                                if (
                                    type(data_index) is int
                                    and 0 <= data_index < min(data_lengths)
                                ):
                                    entry_name = record_fs_names[data_index]
                                    code = record_fs_codes[data_index]
                                    size = record_fs_sizes[data_index]
                                    mtime = record_fs_times[data_index]
                                else:
                                    data_index=None

                                if data_index is not None and size:
                                    size_formatted = f"{size:,}".replace(",", " ")

                                    tooltip_list.append(STR('size   ') + f'   : {bytes_to_str(size)} ({size_formatted} B)')

                                #code = data_tuple[1]
                                if data_index is not None:
                                    is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode[code]

                                    if is_symlink:
                                        tooltip_list.append('')
                                        tooltip_list.append(STR('Symlink'))

                                    if is_bind:
                                        tooltip_list.append('')
                                        tooltip_list.append(STR('Binding (another device)'))

                                    if has_cd:
                                        tooltip_list.append('')
                                        if not cd_ok:
                                            tooltip_list.append(STR('Custom Data Extraction ended with error'))
                                            tooltip_list.append('(' + STR('Double click to show Custom Data') + '.)')
                                        elif cd_aborted:
                                            tooltip_list.append(STR('Custom Data Extraction was aborted'))
                                            tooltip_list.append('(' + STR('Double click to show Custom Data') + '.)')
                                        elif cd_empty:
                                            tooltip_list.append(STR('Custom Data is empty'))
                                        else:
                                            tooltip_list.append('(' + STR('Double click to show Custom Data') + '.)')

                            self.tooltip_lab_configure(text='\n'.join(tooltip_list))

                        if self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_INFO):
                            self.tooltip_deiconify()

                    elif tree.tag_has(self.GROUP,item):
                        if values := tree.item(item,'values'):
                            name = values[0]
                            self.tooltip_lab_configure(text=STR('group') + f'   :{name}')
                        else:
                            self.tooltip_lab_configure(text='')

                    else:
                        self.tooltip_lab_configure(text='unknown_label')

                elif col:
                    coldata=tree.set(item,col)

                    if coldata:
                        self.tooltip_lab_configure(text=coldata)
                        if self.cfg.get(CFG_KEY_SHOW_TOOLTIPS_INFO):
                            self.tooltip_deiconify()

                    else:
                        self.hide_tooltip()

        self.adaptive_tooltip_geometry(event)
    def unschedule_tooltip_widget(self,event):
        if self.tooltip_show_after_widget:
            event.widget.after_cancel(self.tooltip_show_after_widget)
            self.tooltip_show_after_widget = None
    def unschedule_tooltips_tree(self,event):
        if self.tooltip_show_after_tree:
            event.widget.after_cancel(self.tooltip_show_after_tree)
            self.tooltip_show_after_tree = None
    def hide_tooltip(self):
        self.tooltip_withdraw()
    def status_main(self,text='',image='',do_log=True):
        if text != self.status_curr_text or image!=self.status_curr_image:
            self.status_curr_text=text
            self.status_curr_image=image

            self.status_info.configure(text=text,image=image,compound='left')
            self.status_info.update()

            if do_log and text:
                l_info(f'STATUS:{text}')
    def status_main_win(self,text='',image='',do_log=True):
        self.status_main(text.replace('\\\\',chr(92)).replace('\\\\',chr(92)),image,do_log)
    def menu_enable(self):
        norm = self.menubar_norm
        try:
            self.menu_state_stack_pop()
            if not self.menu_state_stack:
                norm('File')
                norm('Help')
            self.toolbar_refresh()
        except Exception as e:
            l_error(e)
    def menu_disable(self):
        disable = self.menubar_disable

        self.menu_state_stack_append('x')
        disable('File')
        disable('Help')
        self.toolbar_refresh()
    def toolbar_refresh(self):
        if not hasattr(self,'toolbar_buttons'):
            return

        busy=bool(self.block_processing_stack)
        records_available=bool(librer_core.records)
        item=self.tree.focus() if hasattr(self,'tree') else ''
        is_record=bool(item and (self.tree.tag_has(self.RECORD_RAW,item) or self.tree.tag_has(self.RECORD,item))) if item else False
        can_select_record=bool(is_record and self.current_record)
        groups_available=bool(librer_core.groups)

        button_states={
            'new':'normal',
            'import':'normal',
            'new_group':'normal',
            'assign_group':'normal' if can_select_record and groups_available else 'disabled',
            'search':'normal' if records_available else 'disabled',
            'about':'normal',
            'license':'normal',
        }

        if busy:
            button_states={key:'disabled' for key in button_states}

        for key,state in button_states.items():
            button=self.toolbar_buttons.get(key)
            if button:
                button.configure(state=state)
    def delete_window_wrapper(self):
        if not self.block_processing_stack:
            self.exit()
        else:
            self.status('WM_DELETE_WINDOW NOT exiting ...')
    def exit(self):
        #print(f'removing temp dir:{self.temp_dir}')
        rmtree(self.temp_dir)

        try:
            self.status('exiting ...')
            self.save_search_dialog_configuration()
            self.cfg.set(CFG_last_dir,self.last_dir)
            self.cfg.set(CFG_geometry,str(self.main.geometry()))
            self.status('saving config ...')
            self.cfg.write()
            self.status('exit.')
        except Exception as e:
            l_error(e)

        #self.main.withdraw()
        sys.exit(0)
    @block
    def settings_show(self):
        dialog = self.get_settings_dialog()
        self.settings_language_original=self.cfg_get(CFG_LANG)
        self.settings_theme_original=self.cfg_get(CFG_THEME)
        self.settings_column_visibility_original=tuple(
            variable.get()
            for _column,_key,variable in self.main_tree_column_options
        )
        self.lang_var.set(self.settings_language_original)
        self.theme_var.set(self.settings_theme_original)

        dialog.show(STR('Settings'))
    def show_search_dialog(self,from_main=True):
        if not self.search_in_progress and not self.block_processing_stack and librer_core.records:
            self._show_search_dialog()
    @block
    def _show_search_dialog(self):
        if self.search_in_progress:
            return
        dialog = self.get_search_dialog()

        self.search_dialog_shown=True
        self.search_parameters_changed()
        self.searching_aborted = False

        self.get_search_results_dialog().show(wait=False)
        dialog.show(wait=False)
        self.store_text_dialog_fields(self.text_dialog_on_search)

    def close_search_dialog(self):
        self.save_search_dialog_configuration(write=True)
        self.search_dialog.hide()
        self.search_dialog_shown=False
    def restore_modeless_dialogs(self):
        if self.cfg.get(CFG_KEY_SHOW_CUSTOM_DATA_DIALOG):
            self._request_custom_data_preview(
                self.tree.focus(),
                open_dialog=True,
            )

        if self.cfg.get(CFG_KEY_SHOW_SEARCH_RESULTS_DIALOG):
            self.get_search_results_dialog().show(wait=False)

        if self.cfg.get(CFG_KEY_SHOW_SEARCH_DIALOG):
            dialog=self.get_search_dialog()
            self.search_dialog_shown=True
            self.search_parameters_changed()
            self.searching_aborted=False
            self.store_text_dialog_fields(self.text_dialog_on_search)
            dialog.show(wait=False)
    def _set_search_ui_busy(self,busy):
        if self.search_dialog_created:
            if busy:
                widget_states={}
                stack=[self.search_dialog.widget]
                stateful_classes={
                    'TButton','TCheckbutton','TCombobox','TEntry','TRadiobutton',
                }
                while stack:
                    parent=stack.pop()
                    for widget in parent.winfo_children():
                        stack.append(widget)
                        if widget.winfo_class() not in stateful_classes:
                            continue
                        try:
                            widget_states[widget]=widget.cget('state')
                            widget.configure(state='disabled')
                        except TclError:
                            continue
                self._search_dialog_widget_states=widget_states
            else:
                for widget,state in getattr(self,'_search_dialog_widget_states',{}).items():
                    try:
                        if widget.winfo_exists():
                            widget.configure(state=state)
                    except TclError:
                        continue
                self._search_dialog_widget_states={}

        if self.search_results_dialog_created:
            if busy:
                self._search_results_tree_was_disabled=self.results_tree.instate(
                    ('disabled',)
                )
                if not self._search_results_tree_was_disabled:
                    self.results_tree.state(('disabled',))
            elif not getattr(self,'_search_results_tree_was_disabled',True):
                self.results_tree.state(('!disabled',))
                self._search_results_tree_was_disabled=True

            state='disabled' if busy else 'normal'
            for button in (
                self.results_clear_button,
                self.results_save_button,
            ):
                button.configure(state=state)

    def save_search_dialog_configuration(self,write=False):
        if self.search_dialog_created:
            dialog=self.search_dialog
            dialog.save_geometry()
            for variable,key in (
                (self.search_range_all,CFG_KEY_search_range_all),
                (self.search_type_folders_var,CFG_KEY_SEARCH_TYPE_FOLDERS),
                (self.search_type_files_var,CFG_KEY_SEARCH_TYPE_FILES),
                (self.search_filename_search_kind_var,CFG_KEY_search_filename_search_kind),
                (self.search_cd_search_kind_var,CFG_KEY_search_cd_search_kind),
                (self.search_size_min_var,CFG_KEY_search_size_min),
                (self.search_size_max_var,CFG_KEY_search_size_max),
                (self.search_modtime_min_var,CFG_KEY_search_modtime_min),
                (self.search_modtime_max_var,CFG_KEY_search_modtime_max),
                (self.search_name_regexp_var,CFG_KEY_search_name_regexp),
                (self.search_name_glob_var,CFG_KEY_search_name_glob),
                (self.search_name_fuzz_var,CFG_KEY_search_name_fuzz),
                (self.search_name_case_sens_var,CFG_KEY_search_name_case_sens),
                (self.search_cd_regexp_var,CFG_KEY_search_cd_regexp),
                (self.search_cd_glob_var,CFG_KEY_search_cd_glob),
                (self.search_cd_fuzz_var,CFG_KEY_search_cd_fuzz),
                (self.search_cd_case_sens_var,CFG_KEY_search_cd_case_sens),
                (self.search_name_fuzzy_threshold,CFG_KEY_SEARCH_FILENAME_FUZZY_THRESHOLD),
                (self.search_cd_fuzzy_threshold,CFG_KEY_SEARCH_CD_FUZZY_THRESHOLD),
            ):
                self.cfg.set(key,variable.get())

        if self.search_results_dialog_created:
            self.search_results_dialog.save_geometry()

        if write:
            write_error=self.cfg.write()
            if write_error:
                l_error(write_error)
    @restore_status_line
    @block
    def clear_search_results(self):
        self.status('Cleaning search results ...')

        librer_core.search_results_clean()

        self_tree_get_children = self.tree.get_children
        nodes_set = set(self_tree_get_children())
        nodes_set_pop = nodes_set.pop
        nodes_set_add = nodes_set.add
        self_tree_item = self.tree.item
        self_FOUND = self.FOUND

        while nodes_set:
            item=nodes_set_pop()

            tags=self_tree_item(item,'tags')
            if self_FOUND in tags:
                tags = set(tags)
                tags.remove(self_FOUND)
                self_tree_item(item,tags=list(tags))

            _ = {nodes_set_add(child) for child in self_tree_get_children(item)}

        self.search_toolbar_tooltip(self.search_toolbar_tooltip_default)

        self.any_valid_search_results = False
        self.all_records_search_results_sum=0
        self.all_records_search_results_can_show=True
        self.search_results_info='0 ' + STR('items') + ' ' + STR('found')
        self.search_result_navigation_current = None
        self.search_result_navigation_order = None
        self.external_search_params_change=True

        try:
            children=self.results_tree.get_children()

            if children:
                self.results_tree.delete(*children)
        except:
            pass
    def set_found(self):
        self_tree_get_children = self.tree.get_children
        self_tree_item = self.tree.item

        self_FOUND = self.FOUND

        for record in librer_core.records:
            record_item = self.record_to_item[record]

            nodes_set = set(self_tree_get_children(record_item))

            nodes_set_pop = nodes_set.pop
            nodes_set_add = nodes_set.add

            #data_index = self.item_to_data_index[item]
            #res_items = [ res_item for res_item,res_size,res_mtime in record.search_results ]
            search_results_indexes = [search_result[3] for search_result in record.search_results]
            #print(f'\n{record.search_results=}')
            #print(f'{res_indexes=},{type(res_indexes[0])}')

            #res_items = [ item for item in nodes_set if self.item_to_data_index.get(item,'') in res_indexes ]
            #print(f'{res_items=}')

            while nodes_set:
                item=nodes_set_pop()

                data_index=self.item_to_data_index.get(item,None)
                #print('  test:',item,data_index,type(data_index))

                #if tuple(self.get_item_record(item)[2]) in res_items:
                if data_index and int(data_index) in search_results_indexes:
                    tags=self_tree_item(item,'tags')

                    self_tree_item(item,tags=list(tags) + [self_FOUND])

                _ = {nodes_set_add(child) for child in self_tree_get_children(item)}
    def select_previous_search_result(self):
        if self.search_in_progress or self.block_processing_stack:
            return
        if not self.block_processing_stack:
            if not self.any_valid_search_results:
                self.show_search_dialog()
            else:
                self.select_search_result(-1)
    def get_search_results_in_tree_order(self):
        sort_params = tuple(self.column_sort_last_params)
        cached_order = getattr(self, 'search_result_navigation_order', None)
        if cached_order is not None and self.search_result_navigation_sort == sort_params:
            return cached_order

        tree = self.tree
        records_in_tree_order = []

        def visit_records(parent_item=''):
            for item in tree.get_children(parent_item):
                record = self.item_to_record.get(item)
                if record is not None:
                    records_in_tree_order.append(record)
                else:
                    visit_records(item)

        visit_records()
        records_in_tree_order_set=set(records_in_tree_order)
        for record in librer_core.records_sorted:
            if record not in records_in_tree_order_set:
                records_in_tree_order_set.add(record)
                records_in_tree_order.append(record)

        colname = self.REAL_SORT_COLUMN[sort_params[0]]
        reverse = sort_params[3]
        if colname not in ('data', 'size', 'ctime'):
            colname = 'data'

        ordered_results = []
        ordered_results_extend=ordered_results.extend
        for record in records_in_tree_order:
            search_results=record.search_results
            if not search_results:
                continue
            sort_results=record.search_items_postroces_and_sort
            sort_results(colname, reverse)
            ordered_results_extend((record, result) for result in search_results)

        self.search_result_navigation_sort = sort_params
        self.search_result_navigation_order = tuple(ordered_results)
        return self.search_result_navigation_order
    def select_next_search_result(self):
        if self.search_in_progress or self.block_processing_stack:
            return
        if not self.block_processing_stack:
            if not self.any_valid_search_results:
                self.show_search_dialog()
            else:
                self.select_search_result(1)
    def save_search_results(self):
        if self.search_in_progress or self.block_processing_stack:
            return
        if report_file_name := asksaveasfilename(parent = self.search_dialog.widget, initialfile = 'librer_search_report.txt',defaultextension=".txt",filetypes=[(STR("All Files"),"*.*"),(STR("Text Files"),"*.txt")]):
            self.status('saving file "%s" ...' % str(report_file_name))

            sep_join = sep.join
            with open(report_file_name,'w') as report_file:
                report_file_write = report_file.write

                report_file_write('# ' + ('\n# ').join(self.search_info_lines) + '\n\n')
                for record in librer_core.records:
                    if record.search_results:
                        report_file_write(f'record:{librer_core.get_record_name(record)}\n')
                        #for path_tuple,res_size,res_mtime,index in record.search_results:
                        for path_tuple,res_size,res_mtime,index in record.search_results:
                            report_file_write(sep_join(path_tuple))

                        report_file_write('\n')

            self.status('file saved: "%s"' % str(report_file_name))
    def show_search_results(self):
        if self.search_in_progress or self.block_processing_stack:
            return
        self._show_search_results()
    @restore_status_line
    @block
    def _show_search_results(self):
        self.status(STR('Building search results...'),do_log=False)
        results_dialog = self.get_search_results_dialog()

        def show_results_dialog():
            if results_dialog.widget.state()=='withdrawn':
                results_dialog.show(wait=False)
            else:
                results_dialog.activate()

        children=self.results_tree.get_children()
        if children:
            self.results_tree.delete(*children)
        self.found_item_to_data={}
        if not self.all_records_search_results_can_show:
            results_dialog.info_label.configure(
                text=STR('Number of items exceeded 100 000.')
            )
            show_results_dialog()
            return

        if not self.results_tree.get_children():
            self_found_item_to_data = self.found_item_to_data={}
            inserted_results=0

            self_results_tree_insert=self.results_tree.insert
            sep_join = sep.join
            for record in librer_core.records:
                if record.search_results:
                    record_name=librer_core.get_record_name(record)
                    record_node = self_results_tree_insert('','end',text=record_name,values=(record_name,0,'',0,''))
                    #len(record.search_results),''

                    if self.cfg.get(CFG_KEY_expand_search_results):
                        self.results_tree.item(record_node,open=True)

                    #for res_item,res_size,res_mtime in sorted(record.search_results,key = lambda x : x) :
                    #TODO
                    #for res_item,res_size,res_mtime in sorted(record.search_results,key = lambda x : x) :

                    #
                    for path_tuple,size,mtime,index in sorted(record.search_results) :
                        path_tuple_joined = sep_join(path_tuple)
                        item=self_results_tree_insert(record_node,'end',text=path_tuple_joined,values=(path_tuple_joined,size,bytes_to_str(size),mtime,strftime('%Y/%m/%d %H:%M:%S',localtime_catched(mtime)),index))
                        self_found_item_to_data[item]=(record,path_tuple,index)
                        inserted_results+=1
                        if inserted_results==1 or inserted_results%1000==0:
                            self.status(f'{STR("Building search results...")} {fnumber(inserted_results)}',do_log=False)

            children = self.results_tree.get_children()

            if children:
                first_item = children[0]

                #self.results_tree.selection_set(first_item)
                self.results_tree.focus(first_item)

            info_text=self.search_results_info
            if not inserted_results and not self.searching_aborted:
                info_text=STR('No results matching search criteria.')
            results_dialog.info_label.configure(text=info_text)

        show_results_dialog()
    def search_parameter_keypress(self,event):
        if self.search_in_progress:
            return 'break'
        key=event.keysym

        if key=='Return':
            self.run_search()
        else:
            self.search_parameters_changed()
    def search_parameters_changed(self,field_name=None,refresh=True):
        if self.search_in_progress:
            return
        try:
            self.search_params_changed=self.external_search_params_change

            sel_range = self.get_selected_records()
            sel_range_info = self.get_range_name()
            #'\n'.join([librer_core.get_record_name(rec) for rec in sel_range])

            self.widget_tooltip(self.search_range_cb1,sel_range_info)

            if self.cfg.get(CFG_KEY_SEARCH_TYPE_FOLDERS) != self.search_type_folders_var.get():
                self.search_params_changed=True
                type_folders_switched=True
            else:
                type_folders_switched=False

            if self.cfg.get(CFG_KEY_SEARCH_TYPE_FILES) != self.search_type_files_var.get():
                self.search_params_changed=True
                type_files_switched=True
            else:
                type_files_switched=False

            if not self.search_type_files_var.get() and not self.search_type_folders_var.get():
                if field_name=='folders':
                   self.search_type_files_var.set(True)
                elif field_name=='files':
                   self.search_type_folders_var.set(True)

            if self.search_type_files_var.get():
                self.search_size_min_entry.configure(state='normal')
                self.search_size_max_entry.configure(state='normal')
                self.search_modtime_min_entry.configure(state='normal')
                self.search_modtime_max_entry.configure(state='normal')
                self.search_size_min_label.configure(state='normal')
                self.search_size_max_label.configure(state='normal')
                self.search_modtime_min_label.configure(state='normal')
                self.search_modtime_max_label.configure(state='normal')
            else:
                self.search_size_min_entry.configure(state='disabled')
                self.search_size_max_entry.configure(state='disabled')
                self.search_modtime_min_entry.configure(state='disabled')
                self.search_modtime_max_entry.configure(state='disabled')
                self.search_size_min_label.configure(state='disabled')
                self.search_size_max_label.configure(state='disabled')
                self.search_modtime_min_label.configure(state='disabled')
                self.search_modtime_max_label.configure(state='disabled')

            if not self.search_params_changed:

                if self.cfg.get(CFG_KEY_search_cd_search_kind) != self.search_cd_search_kind_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_filename_search_kind) != self.search_filename_search_kind_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_range_all) != self.search_range_all.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_size_min) != self.search_size_min_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_size_max) != self.search_size_max_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_modtime_min) != self.search_modtime_min_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_modtime_max) != self.search_modtime_max_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_name_regexp) != self.search_name_regexp_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_name_glob) != self.search_name_glob_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_name_fuzz) != self.search_name_fuzz_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_name_case_sens) != self.search_name_case_sens_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_cd_regexp) != self.search_cd_regexp_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_cd_glob) != self.search_cd_glob_var.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_search_cd_fuzz) != self.search_cd_fuzz_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_search_cd_case_sens) != self.search_cd_case_sens_var.get():
                    self.search_params_changed=True

                elif self.cfg.get(CFG_KEY_SEARCH_FILENAME_FUZZY_THRESHOLD) != self.search_name_fuzzy_threshold.get():
                    self.search_params_changed=True
                elif self.cfg.get(CFG_KEY_SEARCH_CD_FUZZY_THRESHOLD) != self.search_cd_fuzzy_threshold.get():
                    self.search_params_changed=True

            if self.search_filename_search_kind_var.get() == 'regexp':
                self.search_filename_regexp_entry.configure(state='normal')
            else:
                self.search_filename_regexp_entry.configure(state='disabled')

            if self.search_cd_search_kind_var.get() == 'regexp':
                self.search_cd_regexp_entry.configure(state='normal')
            else:
                self.search_cd_regexp_entry.configure(state='disabled')

            if self.search_filename_search_kind_var.get() == 'fuzzy':
                self.search_filename_fuzzy_threshold_lab.configure(state='normal')
                self.search_filename_fuzzy_threshold_entry.configure(state='normal')
                self.search_filename_fuzz_entry.configure(state='normal')
            else:
                self.search_filename_fuzzy_threshold_lab.configure(state='disabled')
                self.search_filename_fuzzy_threshold_entry.configure(state='disabled')
                self.search_filename_fuzz_entry.configure(state='disabled')

            if self.search_cd_search_kind_var.get() == 'fuzzy':
                self.search_cd_fuzzy_threshold_lab.configure(state='normal')
                self.search_cd_fuzzy_threshold_entry.configure(state='normal')
                self.search_cd_fuzz_entry.configure(state='normal')
            else:
                self.search_cd_fuzzy_threshold_lab.configure(state='disabled')
                self.search_cd_fuzzy_threshold_entry.configure(state='disabled')
                self.search_cd_fuzz_entry.configure(state='disabled')

            if self.search_filename_search_kind_var.get() == 'glob':
                self.search_filename_case_sens_cb.configure(state='normal')
                self.search_filename_glob_entry.configure(state='normal')
            else:
                self.search_filename_case_sens_cb.configure(state='disabled')
                self.search_filename_glob_entry.configure(state='disabled')

            if self.search_cd_search_kind_var.get() == 'glob':
                self.cd_case_sens_cb.configure(state='normal')
                self.search_cd_glob_entry.configure(state='normal')
            else:
                self.cd_case_sens_cb.configure(state='disabled')
                self.search_cd_glob_entry.configure(state='disabled')

            if self.search_params_changed:
                self.search_result_record_index=0
                self.search_result_index=0
                self.search_result_navigation_current=None
                self.search_result_navigation_order=None

            if refresh:
                self.search_dialog.widget.update()

        except Exception as e:
            self.search_result_record_index=0
            self.search_result_index=0
            self.search_result_navigation_current=None
            self.search_result_navigation_order=None
            self.search_params_changed=True
            self.external_search_params_change=True
            l_error(e)

        return True #for entry validation
    def invalidate_search_results(self):
        self.any_valid_search_results=False
    def get_range_name(self):
        if self.current_group:
            return STR('group:') + str(self.current_group)

        if self.current_record:
            return STR('record:') + str(self.current_record.header.label)

        return ()
    def get_selected_records(self):
        if self.current_group:
            return librer_core.get_records_of_group(self.current_group)

        if self.current_record:
            return [self.current_record]

        return ()
    @restore_status_line
    def run_search(self):
        if self.search_in_progress:
            return

        self._search_results_dialog_close_requested=False
        self.search_params_changed=True
        self.search_in_progress=True
        self.search_completed=False
        main_tree_was_disabled=self.tree.instate(('disabled',))
        self.processing_off('run_search')
        try:
            if not main_tree_was_disabled:
                self.tree.state(('disabled',))
            self._set_search_ui_busy(True)
            result=self._execute_search()
            self.search_completed=True
        finally:
            self.search_in_progress=False
            try:
                self._set_search_ui_busy(False)
            finally:
                try:
                    self.search_parameters_changed(refresh=False)
                finally:
                    try:
                        if not main_tree_was_disabled:
                            self.tree.state(('!disabled',))
                    finally:
                        self.processing_on()

        if self.search_dialog_created:
            self.search_dialog.widget.update_idletasks()
        if self.search_completed:
            self._show_search_results()
            if self.any_valid_search_results and self.cfg.get(CFG_KEY_SELECT_SEARCH_RESULT):
                self.select_search_result(1)
            if self._search_results_dialog_close_requested:
                self.search_results_dialog.hide()
            else:
                self.search_results_dialog.activate()
        return result

    def _execute_search(self):
        if self.search_params_changed:
            self.clear_search_results()

            self.searching_aborted = False

            self.action_abort = False
            search_range_all = self.search_range_all.get()

            search_size_min = self.search_size_min_var.get()
            search_size_max = self.search_size_max_var.get()

            search_modtime_min = self.search_modtime_min_var.get()
            search_modtime_max = self.search_modtime_max_var.get()

            search_name_regexp = self.search_name_regexp_var.get()
            search_name_glob = self.search_name_glob_var.get()
            search_name_fuzz = self.search_name_fuzz_var.get()
            search_name_case_sens = self.search_name_case_sens_var.get()

            search_cd_search_kind = self.search_cd_search_kind_var.get()
            search_type_files_var = self.search_type_files_var.get()
            search_type_folders_var = self.search_type_folders_var.get()

            search_cd_regexp = self.search_cd_regexp_var.get()
            search_cd_glob = self.search_cd_glob_var.get()
            search_cd_fuzz = self.search_cd_fuzz_var.get()
            search_cd_case_sens = self.search_cd_case_sens_var.get()

            search_filename_search_kind = self.search_filename_search_kind_var.get()

            search_name = search_name_regexp if search_filename_search_kind=='regexp' else search_name_glob if search_filename_search_kind=='glob' else search_name_fuzz if search_filename_search_kind=='fuzzy' else ''
            search_cd = search_cd_regexp if search_cd_search_kind=='regexp' else search_cd_glob if search_cd_search_kind=='glob' else search_cd_fuzz if search_cd_search_kind=='fuzzy' else ''

            filename_fuzzy_threshold = self.search_name_fuzzy_threshold.get()
            cd_fuzzy_threshold = self.search_cd_fuzzy_threshold.get()

            self.search_info_lines=[]
            search_info_lines_append = self.search_info_lines.append
            if search_range_all:
                search_info_lines_append(STR('Search in all records'))
                sel_range = librer_core.records
            else:
                sel_range = self.get_selected_records()

                sel_range_info = self.get_range_name()
                search_info_lines_append(STR('Search in') + ' ' + str(sel_range_info))

            sel_range_len = len(sel_range)
            files_search_quant = sum([record.header.quant_files+record.header.quant_folders for record in sel_range])

            if files_search_quant==0:
                self.info_dialog_on_search.show(STR('Search aborted.'),STR('No files in records.'))
                return 1

            if search_filename_search_kind == 'regexp':
                if search_name_regexp:
                    if res := test_regexp(search_name_regexp):
                        self.info_dialog_on_search.show(STR('regular expression error'),res)
                        return
                    search_info_lines_append(STR('Regular expression on path element') + f':"{search_name_regexp}"')
                else:
                    self.info_dialog_on_search.show(STR('regular expression empty'),'(' + STR('for path element') + ')')
                    return
            elif search_filename_search_kind == 'glob':
                if search_name_glob:
                    info_str = STR('Glob expression on path element') + ':"' + str(search_name_glob) + '"'
                    if search_name_case_sens:
                        search_info_lines_append(info_str + ' ' + '(' + STR('Case sensitive') + ')' )
                    else:
                        search_info_lines_append(info_str)
                else:
                    self.info_dialog_on_search.show(STR('glob expression empty'),'(' + STR('for path element') + ')')
                    return
            elif search_filename_search_kind == 'fuzzy':
                if search_name_fuzz:
                    try:
                        float(filename_fuzzy_threshold)
                    except ValueError:
                        self.info_dialog_on_search.show(STR('fuzzy threshold error'),STR("wrong threshold value") + ":" + str(filename_fuzzy_threshold) )
                        return
                    search_info_lines_append(STR('Fuzzy match on path element') + f':"{search_name_fuzz}" (...>{filename_fuzzy_threshold})')
                else:
                    self.info_dialog_on_search.show(STR('fuzzy expression error'),STR('empty expression'))
                    return

            if search_cd_search_kind == 'without':
                search_info_lines_append(STR('Files without Custom Data'))
            elif search_cd_search_kind == 'any':
                search_info_lines_append(STR('Files with any correct Custom Data'))
            elif search_cd_search_kind == 'error':
                search_info_lines_append(STR('Files with error on CD extraction'))
            elif search_cd_search_kind == 'empty':
                search_info_lines_append(STR('Files with empty CD value'))
            elif search_cd_search_kind == 'aborted':
                search_info_lines_append(STR('Files with aborted CD extraction'))
            elif search_cd_search_kind == 'regexp':
                if search_cd_regexp:
                    if res := test_regexp(search_cd_regexp):
                        self.info_dialog_on_search.show(STR('regular expression error'),res)
                        return
                    search_info_lines_append(STR('Regular expression on Custom Data') + f' :"{search_cd_regexp}"')
                else:
                    self.info_dialog_on_search.show(STR('regular expression empty'),STR('(for Custom Data)'))
                    return
            elif search_cd_search_kind == 'glob':
                if search_cd_glob:
                    info_str = STR('Glob expression on Custom Data') + f' :"{search_cd_glob}"'
                    if search_cd_case_sens:
                        search_info_lines_append(info_str + ' ' + '(' + STR('Case sensitive') + ')')
                    else:
                        search_info_lines_append(info_str)
                else:
                    self.info_dialog_on_search.show(STR('glob expression empty'),STR('(for Custom Data)'))
                    return
            elif search_cd_search_kind == 'fuzzy':
                if search_cd_fuzz:
                    try:
                        float(cd_fuzzy_threshold)
                    except ValueError:
                        self.info_dialog_on_search.show(STR('fuzzy threshold error'),f"wrong threshold value:{cd_fuzzy_threshold}")
                        return
                    search_info_lines_append(STR('Fuzzy match on Custom Data') + f':"{search_cd_fuzz}" (...>{cd_fuzzy_threshold})')

                else:
                    self.info_dialog_on_search.show(STR('fuzzy expression error'),STR('empty expression'))
                    return

            if search_size_min:
                min_num = str_to_bytes(search_size_min)
                if min_num == -1:
                    self.info_dialog_on_search.show(STR('min size value error'),f'fix "{search_size_min}"')
                    return
                search_info_lines_append(STR('Min size') + f':{search_size_min}')
            else:
                min_num = ''

            if search_size_max:
                max_num = str_to_bytes(search_size_max)
                if max_num == -1:
                    self.info_dialog_on_search.show(STR('max size value error'),f'fix "{search_size_max}"')
                    return
                search_info_lines_append(STR('Max size') + f':{search_size_max}')
            else:
                max_num = ''

            if search_size_min and search_size_max:
                if max_num<min_num:
                    self.info_dialog_on_search.show('error','max size < min size')
                    return

            t_min=None
            if search_modtime_min:
                try:
                    t_min = int(mktime(parse_datetime(search_modtime_min).timetuple()))
                except Exception as te:
                    self.info_dialog_on_search.show('file modification time min error ',f'{search_modtime_min}\n{te}')
                    return
                search_info_lines_append(STR('Min modtime') + f':{search_modtime_min}')
            t_max=None
            if search_modtime_max:
                try:
                    t_max = int(mktime(parse_datetime(search_modtime_max).timetuple()))
                except Exception as te:
                    self.info_dialog_on_search.show('file modification time max error ',f'{search_modtime_max}\n{te}')
                    return
                search_info_lines_append(STR('Max modtime') + f':{search_modtime_max}')

            self.cfg.set(CFG_KEY_search_range_all,search_range_all)
            self.cfg.set(CFG_KEY_search_cd_search_kind,search_cd_search_kind)

            self.cfg.set(CFG_KEY_SEARCH_TYPE_FOLDERS,search_type_folders_var)
            self.cfg.set(CFG_KEY_SEARCH_TYPE_FILES,search_type_files_var)

            self.cfg.set(CFG_KEY_search_filename_search_kind,search_filename_search_kind)

            self.cfg.set(CFG_KEY_search_size_min,search_size_min)
            self.cfg.set(CFG_KEY_search_size_max,search_size_max)

            self.cfg.set(CFG_KEY_search_modtime_min,search_modtime_min)
            self.cfg.set(CFG_KEY_search_modtime_max,search_modtime_max)

            self.cfg.set(CFG_KEY_search_name_regexp,search_name_regexp)
            self.cfg.set(CFG_KEY_search_name_glob,search_name_glob)
            self.cfg.set(CFG_KEY_search_name_fuzz,search_name_fuzz)
            self.cfg.set(CFG_KEY_search_name_case_sens,search_name_case_sens)

            self.cfg.set(CFG_KEY_search_cd_regexp,search_cd_regexp)
            self.cfg.set(CFG_KEY_search_cd_glob,search_cd_glob)
            self.cfg.set(CFG_KEY_search_cd_fuzz,search_cd_fuzz)
            self.cfg.set(CFG_KEY_search_cd_case_sens,search_cd_case_sens)

            self.cfg.set(CFG_KEY_SEARCH_FILENAME_FUZZY_THRESHOLD,filename_fuzzy_threshold)
            self.cfg.set(CFG_KEY_SEARCH_CD_FUZZY_THRESHOLD,cd_fuzzy_threshold)

            self_progress_dialog_on_search = self.get_progress_dialog_on_search()

            max_subprocesses=self.cfg.get(CFG_KEY_MAX_SUBPROCESSES)

            search_thread=Thread(target=lambda : librer_core.search_items_in_records(self.temp_dir,sel_range,
                min_num,max_num,
                t_min,t_max,
                search_filename_search_kind,search_name,search_name_case_sens,
                search_cd_search_kind,search_cd,search_cd_case_sens,
                filename_fuzzy_threshold,cd_fuzzy_threshold,search_type_folders_var,search_type_files_var,max_subprocesses),daemon=True)
            self.status(STR('Searching...'),do_log=False)
            search_thread.start()

            search_thread_is_alive = search_thread.is_alive

            wait_var=BooleanVar()
            wait_var.set(False)

            #############################

            self_progress_dialog_on_search.lab_l1.configure(text='Records:')
            self_progress_dialog_on_search.lab_l2.configure(text='Files:' )
            self_progress_dialog_on_search.lab_r1.configure(text='--')
            self_progress_dialog_on_search.lab_r2.configure(text='--' )
            self_progress_dialog_on_search.show(STR('Search progress'))

            records_len = len(librer_core.records)
            if records_len==0:
                self.info_dialog_on_search.show(STR('Search aborted.'),STR('No records.'))
                return

            self_progress_dialog_on_search_progr1var_set = self.progress_dialog_on_search.progr1var.set
            self_progress_dialog_on_search_progr2var_set = self.progress_dialog_on_search.progr2var.set

            self_progress_dialog_on_search_update_lab_text = self.progress_dialog_on_search.update_lab_text

            self_progress_dialog_on_search_lab_r1_config = self.progress_dialog_on_search.lab_r1.config
            self_progress_dialog_on_search_lab_r2_config = self.progress_dialog_on_search.lab_r2.config

            update_once=True
            self_ico_empty = self.ico_empty
            prev_curr_files = curr_files = 0

            wait_var_set = wait_var.set
            wait_var_get = wait_var.get
            self_main_after = self.main.after
            self_main_wait_variable = self.main.wait_variable
            self_progress_dialog_on_search_update_lab_image = self_progress_dialog_on_search.update_lab_image
            self_get_hg_ico = self.get_hg_ico

            #librer_core_files_search_quant = librer_core.files_search_quant
            fnumber_files_search_quant = fnumber(files_search_quant)
            fnumber_sel_range_len = fnumber(sel_range_len)

            time_without_busy_sign=0
            last_status_percent=-1

            while search_thread_is_alive():
                now=time()
                ######################################################################################

                change0 = self_progress_dialog_on_search_update_lab_text(0,librer_core.info_line)
                change3 = self_progress_dialog_on_search_update_lab_text(3,STR('Found Files') + f': {fnumber(librer_core.search_res_quant)}' )

                curr_files = librer_core.total_search_progress
                status_percent=int(curr_files*100.0/files_search_quant) if files_search_quant else 0
                if status_percent!=last_status_percent:
                    last_status_percent=status_percent
                    self.status(f'{STR("Searching...")} {status_percent}% ({fnumber(curr_files)}/{fnumber_files_search_quant})',do_log=False)

                self_progress_dialog_on_search_progr1var_set(librer_core.records_perc_info)
                self_progress_dialog_on_search_progr2var_set(curr_files * 100.0 / files_search_quant)

                self_progress_dialog_on_search_lab_r1_config(text=f'{fnumber(librer_core.search_record_nr)} / {fnumber_sel_range_len}')
                self_progress_dialog_on_search_lab_r2_config(text=f'{fnumber(curr_files)} / {fnumber_files_search_quant}')

                if self.action_abort:
                    librer_core.abort()

                if change0 or change3 or prev_curr_files != curr_files:
                    prev_curr_files = curr_files

                    time_without_busy_sign=now

                    if update_once:
                        update_once=False
                        self_progress_dialog_on_search_update_lab_image(2,self_ico_empty)
                else :
                    if now>time_without_busy_sign+1.0:
                        self_progress_dialog_on_search_update_lab_image(2,self_get_hg_ico())
                        update_once=True

                self_main_after(25,lambda : wait_var_set(not wait_var_get()))
                self_main_wait_variable(wait_var)
                ######################################################################################

            search_thread.join()
            self_progress_dialog_on_search.hide(True)

            #gc_collect()
            #gc_enable()

            colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params
            #print('\npre sort info colname:',colname,'is_numeric',is_numeric,'reverse:',reverse)
            colname_real = self.REAL_SORT_COLUMN[colname]
            #print('colname_real:',colname_real)

            if self.action_abort:
                self.all_records_search_results_sum=sum(
                    len(record.search_results) for record in librer_core.records
                )
                self.any_valid_search_results=bool(self.all_records_search_results_sum)
                self.all_records_search_results_can_show=(
                    self.all_records_search_results_sum<100000
                )
                self.search_results_info='Aborted'

                self.searching_aborted = True
            else:
                self.all_records_search_results_sum = sum([len(record.search_results) for record in librer_core.records])
                self.any_valid_search_results=bool(self.all_records_search_results_sum>0)
                self.all_records_search_results_can_show = bool(self.all_records_search_results_sum<100000)
                search_results_quant_sum_format = fnumber(self.all_records_search_results_sum)

                for record in librer_core.records:
                    if record.decompressed_filestructure:
                        record.search_items_postroces_and_sort(colname_real,reverse)

                self.searching_aborted = False
                #abort_info = '\n' + STR('Searching aborted. Results may be incomplete.') if self.action_abort else ''
                #abort_info = '\n' + STR('Searching aborted.') if self.action_abort else ''

                self.set_found()

                search_info = '\n'.join(self.search_info_lines)

                #self.search_results_info = f"{search_info}\n" + STR("found") + ": " + str(search_results_quant_sum_format) + ' ' + STR('items') + '.\n' + abort_info
                self.search_results_info = str(search_results_quant_sum_format) + ' ' + STR('items') + ' ' + STR('found')
                # + abort_info
                self.search_toolbar_tooltip(f"available search results: {search_results_quant_sum_format}")

                if not self.searching_aborted and self.any_valid_search_results:
                    self.external_search_params_change=False
    def get_child_of_name(self,record,item,child_name):
        self_tree = self.tree

        self_item_to_data_index = self.item_to_data_index
        if not getattr(record,'decompressed_filestructure',False) and not self.access_filestructure(record):
            return None
        record_fs_names = getattr(record,'fs_names',None)
        if record_fs_names is None:
            return None

        #mozna by to zcachowac ale jest kwestia sortowania
        for child in self_tree.get_children(item):
            data_index = self_item_to_data_index.get(child)
            if (
                type(data_index) is int
                and 0 <= data_index < len(record_fs_names)
                and record_fs_names[data_index]==child_name
            ):
                return child
        return None
    @restore_status_line
    @block
    def select_search_result(self,mod,record_par=None,subpath_list_par=None):
        if self.search_in_progress:
            return
        self.status(STR('Selecting search result...'),do_log=False)
        status_to_set=None
        self_tree = self.tree
        if self.any_valid_search_results:
            ordered_results = self.get_search_results_in_tree_order()
            if not ordered_results:
                self.search_result_navigation_current = None
                return

            current = self.search_result_navigation_current
            current_index = next(
                (
                    position
                    for position, (candidate_record, candidate_result) in enumerate(ordered_results)
                    if current == (candidate_record, str(candidate_result[3]))
                ),
                None,
            )
            if current_index is None:
                navigation_index = 0 if mod > 0 else len(ordered_results) - 1
            else:
                navigation_index = (current_index + mod) % len(ordered_results)

            for attempt in range(len(ordered_results)):
                record, result = ordered_results[navigation_index]
                path_tuple,res_size,res_mtime,index = result
                record_item = self.record_to_item.get(record)
                current_item = record_item

                if current_item:
                    parent = self_tree.parent(record_item)
                    while parent:
                        self_tree.item(parent, open=True)
                        parent = self_tree.parent(parent)

                    self.open_item(current_item)
                    for item_name in path_tuple:
                        child_item = self.get_child_of_name(record,current_item,item_name)
                        if not child_item:
                            current_item = None
                            break
                        current_item = child_item
                        self.open_item(current_item)

                if current_item:
                    record_search_results = record.search_results
                    self.search_result_index = record_search_results.index(result)
                    self.search_result_record_index = librer_core.records_sorted.index(record)
                    self.search_result_navigation_current = (record, str(index))
                    status_to_set=(
                        f'record search result: {fnumber(self.search_result_index + 1)} / '
                        f'{fnumber(len(record_search_results))} / '
                        f'{fnumber(self.all_records_search_results_sum)}'
                    )
                    self_tree.see(current_item)
                    self.visible_items_uptodate = False
                    self.visible_items_update()
                    self.sel_item = current_item
                    self.see_direction=mod
                    self.select_and_focus(current_item)
                    break

                if attempt + 1 < len(ordered_results):
                    navigation_index = (navigation_index + mod) % len(ordered_results)
            else:
                self.info_dialog_on_main.show(
                    STR('Search result is no longer available in the tree.'),
                    STR('Search results'),
                )

        if status_to_set:
            self.status(status_to_set)
    def goto_next_prev(self,direction):
        tree=self.tree

        item=tree.focus()

        if item:
            item_to_sel = tree.next(item) if direction==1 else tree.prev(item)

            if not item_to_sel:
                record_item,record_name,subpath_list = self.get_item_record(item)

                item_to_sel = tree.next(record_item) if direction==1 else tree.prev(record_item)

                if not item_to_sel:
                    parent=tree.parent(item)

                    if direction==1:
                        if parent:
                            item_to_sel = tree.next(parent)
                    else:
                        item_to_sel=parent

            if item_to_sel:
                self.select_and_focus(item_to_sel)
    def goto_page(self,direction):
        tree=self.tree
        previous_view=tree.yview()
        tree.yview_scroll(direction,'pages')
        tree.update_idletasks()
        if tree.yview()==previous_view:
            return

        height=tree.winfo_height()
        row_height=max(1,self.rowhight)
        row_positions=(
            range(height-1,-1,-row_height)
            if direction>0
            else range(0,height,row_height)
        )
        for y in row_positions:
            if target_item:=tree.identify_row(y):
                self.select_and_focus(target_item)
                return

        current_item=tree.focus() or self.sel_item
        if current_item:
            self.select_and_focus(current_item)
    @block
    def goto_border_node(self,index):
        tree=self.tree

        item=tree.focus()
        parent=tree.parent(item)

        if parent:
            children = self.tree_get_children(parent)
        else:
            children = self.tree_get_children()

        if children:
            if next_item:=children[index]:
                self.select_and_focus(next_item)
    def visible_items_update(self):
        if not self.visible_items_uptodate:
            self.visible_items=tuple(self.get_visible_items())
            self.visible_items_max_index = len(self.visible_items)-1
            self.visible_items_uptodate=True
    def focus_tree_item(self,item):
        tree=self.tree
        if item and tree.exists(item):
            self.select_and_focus(item)
            tree.focus_set()
            return True

        self.sel_item=None
        tree.focus('')
        self.tree_on_select()
        return False
    def focus_nearest_tree_item(self,removed_item,previous_visible_items):
        tree=self.tree
        current_visible_items=[
            item for item in self.get_visible_items()
            if item and tree.exists(item)
        ]
        if not current_visible_items:
            return self.focus_tree_item(None)

        try:
            removed_index=previous_visible_items.index(removed_item)
        except ValueError:
            removed_index=0

        current_visible_set=set(current_visible_items)
        candidates=[
            (abs(index-removed_index),index<removed_index,index,item)
            for index,item in enumerate(previous_visible_items)
            if item in current_visible_set
        ]
        if candidates:
            target=min(candidates)[-1]
        else:
            target=current_visible_items[min(removed_index,len(current_visible_items)-1)]
        return self.focus_tree_item(target)
    def get_visible_items(self,item=""):
        self_tree_get_children = self.tree.get_children
        self_get_visible_items=self.get_visible_items
        if self.tree.item(item,"open") or item=="":
            return [item] + [grandchild for child in self_tree_get_children(item) for grandchild in self_get_visible_items(child)]
        else:
            return [item]
    def type_to_select_tree_node(self,char):
        now=perf_counter()
        previous_buffer=getattr(self,'tree_typeahead_buffer','')
        previous_time=getattr(self,'tree_typeahead_time',0)
        continuing=now-previous_time<=1.0
        repeated_character=(
            continuing
            and previous_buffer
            and len(set(previous_buffer.casefold()))==1
            and previous_buffer.casefold()==char.casefold()*len(previous_buffer)
        )

        if not continuing or repeated_character:
            search_text=char
            search_after_current=True
        else:
            search_text=previous_buffer+char
            search_after_current=False

        self.tree_typeahead_buffer=search_text
        self.tree_typeahead_time=now

        tree=self.tree
        visible_items=[item for item in self.get_visible_items() if item]
        if not visible_items:
            return False

        current_item=tree.focus()
        try:
            current_index=visible_items.index(current_item)
        except ValueError:
            current_index=-1
        start_index=max(0,current_index+int(search_after_current))
        candidates=visible_items[start_index:]+visible_items[:start_index]
        folded_search_text=search_text.casefold()

        for item in candidates:
            label=tree.item(item,'text')
            if isinstance(label,str) and label.casefold().startswith(folded_search_text):
                self.see_direction=1
                self.select_and_focus(item)
                return True
        return False
    def get_next_index(self,index,offset,max_val):
        res=index+offset
        return max_val if res>max_val else res
    def get_prev_index(self,index,offset):
        res=index-offset
        return 0 if res<0 else res
    def wrapped_see(self, item, show_children=False):
        self.tree.see(item)

        if show_children:
            children = self.tree.get_children(item)
            children_len=len(children)
            if children_len:
                child_index=min(self.rows_all,children_len-1)
                self.tree.see(children[child_index])

        self.tree.update()

        return

        self_tree = self.tree
        try:
            item_index=self.visible_items.index(item)
        except:
            self_tree.see(item)
            return

        if self.see_direction<0:
            try:
                pi=self.get_prev_index(item_index,self.rows_offset_minus)

                prev_item=self.visible_items[pi]

                if prev_item:
                    self_tree.see(prev_item)
                else:
                    self_tree.see(item)
            except:
                self_tree.see(item)

        elif self.see_direction>0:
            try:
                ni=self.get_next_index(item_index,self.rows_offset_plus,self.visible_items_max_index)
                next_item=self.visible_items[ni]

                if next_item:
                    self_tree.see(next_item)
                else:
                    self_tree.see(item)
            except:
                self_tree.see(item)
        else:
            self_tree.see(item)

        self_tree.update()
    def tree_item_focused(self,item,can_move=True):
        self_tree = self.tree

        if can_move:
            self.wrapped_see(item)
            self_tree.update()

        if item:
            if self_tree.tag_has(self.GROUP,item):
                values = self_tree.item(item,'values')
                if values:
                    self.current_group=values[0]
                else:
                    self.current_group=None

                self.status_record.configure(image = self.ico_empty, text = '---',compound='left')
                self.current_record = None
                self.current_subpath_list = None
            else:
                self.current_group = None

                record_item,record_name,subpath_list = self.get_item_record(item)
                if record_item in self.item_to_record:
                    record = self.item_to_record[record_item]

                    self.current_subpath_list = subpath_list
                    if record != self.current_record:
                        self.current_record = record
                        if not self.cfg.get(CFG_KEY_search_range_all):
                            self.external_search_params_change = True

                    image=self_tree.item(record_item,'image')

                    self.status_record.configure(image = image, text = record_name,compound='left')
                    self.widget_tooltip(self.status_record,librer_core.record_info_alias_wrapper(record,record.txtinfo_basic + '\n\n(' + STR('Click to show full record info') + ')') )
                else:
                    self.status_record.configure(image = '', text = '')
                    self.widget_tooltip(self.status_record,'')
                    self.current_record = None
                    self.current_subpath_list = None
                    self.status_record.configure(image = self.ico_empty, text = '---',compound='left')
        else:
            self.status_record.configure(image = self.ico_empty, text = '---',compound='left')
            self.current_record = None
            self.current_group = None
            self.current_subpath_list = None

        self.toolbar_refresh()
        self.custom_data_preview_selection_changed(item)
    def tree_configure(self):
        try:
            self.rows_all = int(self.tree.winfo_height() / self.rowhight -5 )

            self.rows_offset_plus = int( self.rows_all * 0.75 - 1)
            self.rows_offset_minus = int( self.rows_all *0.25 - 1)
        except :
            self.rows_all = 0
            self.rows_offset_plus = 0
            self.rows_offset_minus = 0
    def tree_on_select(self,can_move=True):
        if self.search_in_progress:
            return
        item = self.tree.focus()

        if item:
            self.sel_item = item
            record_item,record_name,subpath_list = self.get_item_record(item)
            self.status(sep.join(subpath_list))

            self.tree_item_focused(item,can_move)
    def get_last_visible_descendant(self, item):
        while self.tree.item(item, "open"):

            children = self.tree.get_children(item)
            if not children:
                break
            item = children[-1]
        return item
    def get_next_visible_item(self, item):
        self_tree_get_children=self.tree.get_children
        if item:
            if self.tree.item(item, "open"):
                if children := self_tree_get_children(item):
                    return children[0]

            self_tree_parent=self.tree.parent
            while item:
                parent = self_tree_parent(item)
                siblings = self_tree_get_children(parent)
                index = siblings.index(item)

                if index + 1 < len(siblings):
                    return siblings[index + 1]

                item = parent

        return None
    @key_press_guard
    def key_press(self,event):
        if not self.block_processing_stack:

            self.hide_tooltip()
            self.menubar_unpost()
            self.popup_unpost()

            tree=event.widget

            try:
                tree.selection_remove(tree.selection())
            except:
                pass

            self.visible_items_update()
            try:
                item=tree.focus()
                key=event.keysym
                event_char=getattr(event,'char','')
                event_str=str(event)
                has_typeahead_modifier=any(
                    modifier in event_str
                    for modifier in ('Control','Alt','Mod1','Mod5','Command')
                )
                if event_char and event_char.isprintable() and not has_typeahead_modifier:
                    self.type_to_select_tree_node(event_char)
                    return "break"
                self.tree_typeahead_buffer=''

                if key in ("Prior","Next"):
                    direction=self.KEY_DIRECTION[key]
                    self.see_direction=direction
                    self.goto_page(direction)
                    return "break"
                elif key=="Home":
                    self.see_direction = -1
                    self.goto_border_node(0)
                    return "break"
                elif key=="End":
                    self.see_direction = 1
                    self.goto_border_node(-1)
                    return "break"
                elif key == "Up":
                    self.see_direction = -1

                    if item:
                        parent = tree.parent(item)
                        siblings = tree.get_children(parent)

                        index = siblings.index(item)

                        if index > 0:
                            self.select_and_focus(self.get_last_visible_descendant(siblings[index-1]))
                        else:
                            if parent:
                                self.select_and_focus(parent)

                    return "break"
                elif key=="Down":
                    self.see_direction = 1
                    if next_item := self.get_next_visible_item(self.sel_item):
                        self.select_and_focus(next_item)
                        return "break"
                elif key in ("Return","KP_Enter"):
                    alt_pressed = ('0x20000' in event_str) if windows else ('Mod1' in event_str or 'Mod5' in event_str)
                    ctrl_pressed = 'Control' in event_str
                    shift_pressed = 'Shift' in event_str

                    if alt_pressed:
                        self.record_info()
                        return "break"
                    elif ctrl_pressed:
                        if shift_pressed:
                            self.open_location()
                        else:
                            self.open_file()
                        return "break"
                    elif self.show_customdata():
                        return "break"
                    elif item and tree.get_children(item):
                        if tree.item(item,"open"):
                            tree.item(item,open=False)
                            self.close_item(item)
                        else:
                            if tree.set(item,'opened')=='0':
                                self.open_item(item)
                            tree.item(item,open=True)
                            self.visible_items_update()
                            self.wrapped_see(item,True)
                    return "break"

                elif key == "Alt_L":
                    return "break"
                elif key == "Left":
                    if tree.get_children(self.sel_item):
                        if tree.item(self.sel_item, "open"):
                            tree.item(self.sel_item, open=False)
                            self.close_item(self.sel_item)
                            return "break"
                        else:
                            if parent:=tree.parent(item):
                                self.sel_item = parent
                                self.select_and_focus(parent)
                                return "break"

                elif key == "Right":
                    if item and tree.get_children(item):
                        if tree.set(item,'opened')=='0':
                            self.open_item(item)
                        if not tree.item(item,"open"):
                            tree.item(item,open=True)
                        self.visible_items_update()
                        self.see_direction=1
                        self.select_and_focus(item)
                    return "break"
                elif key == "Q" or key == "q":
                    ctrl_pressed = 'Control' in event_str
                    if ctrl_pressed:
                        self.exit()
                else:
                    #print(key)

                    #alt_pressed = ('0x20000' in event_str) if windows else ('Mod1' in event_str or 'Mod5' in event_str)
                    #ctrl_pressed = 'Control' in event_str
                    #shift_pressed = 'Shift' in event_str

                    pass

            except Exception as e:
                l_error(e)
                self.info_dialog_on_main.show('INTERNAL ERROR key_press',str(e))
    def select_and_focus(self,item):
        #print('select_and_focus',item)
        self_tree = self.tree

        self.sel_item=item
        self.tree_focus(item)
        self.tree_item_focused(item)

        #self_tree.see(item)
        self_tree.update()

        self.wrapped_see(item)
    def tree_on_mouse_button_press_search_results(self,event):
        if self.search_in_progress or self.block_processing_stack:
            return 'break'
        tree=event.widget
        region = tree.identify("region", event.x, event.y)

        if region != 'separator':
            if region == 'heading':
                col_nr = tree.identify_column(event.x)
                colname = col_nr if col_nr=='#0' else tree.column(col_nr,'id')

                #print('colname:',colname)
                ##0,size_h,ctime_h

                #if colname in self.REAL_SORT_COLUMN:
                self.column_sort_click_results(tree,colname)

                #    self.column_sort_click(tree,colname)
            elif item:=tree.identify('item',event.x,event.y):
                pass
    def tree_on_mouse_button_press(self,event):
        if not self.block_processing_stack:
            self.menubar_unpost()
            self.hide_tooltip()
            self.popup_unpost()

            tree=self.tree
            region = tree.identify("region", event.x, event.y)

            self.see_direction=0

            if region != 'separator':
                if region == 'heading':
                    col_nr = tree.identify_column(event.x)
                    colname = col_nr if col_nr=='#0' else tree.column(col_nr,'id')

                    if colname in self.REAL_SORT_COLUMN:
                        self.column_sort_click(tree,colname)
                    else :
                        print('unknown col:',col_nr,colname)
                elif item:=tree.identify('item',event.x,event.y):
                    #tree.selection_remove(tree.selection())

                    self.select_and_focus(item)
                    #tree.focus(item)
                    #self.tree_on_select(False)
                    self.set_search_result_record_index()

                    self.set_search_result_indexes(self.current_subpath_list)
        else:
            return "break"
    def menubar_unpost(self):
        for menu in (getattr(self,'file_cascade',None),getattr(self,'help_cascade',None)):
            if menu:
                try:
                    menu.unpost()
                except Exception as e:
                    l_error(e)
    def context_menu_show(self,event):
        if not self.block_processing_stack:
            tree=self.tree

            if tree.identify("region", event.x, event.y) == 'heading':
                return

            tree.focus_set()
            self.tree_on_mouse_button_press(event)
            tree.update()

            item=self.tree.focus()

            is_group = bool(self.tree.tag_has(self.GROUP,item))

            if self.current_record:
                record_item = self.record_to_item[self.current_record]
                is_record_loaded = bool(self.tree.tag_has(self.RECORD,record_item))
            else:
                is_record_loaded = False

            is_record = bool(self.tree.tag_has(self.RECORD_RAW,item) or self.tree.tag_has(self.RECORD,item))

            record_in_group = is_record and bool(librer_core.get_record_group(self.current_record))

            there_are_groups = bool(librer_core.groups)

            pop=self.popup

            pop.delete(0,'end')

            pop_add_separator = pop.add_separator
            pop_add_command = pop.add_command

            state_on_records = 'normal' if is_record else 'disabled'

            state_on_records_or_groups = 'normal' if is_record or is_group else 'disabled'

            c_nav = Menu(self.menubar,tearoff=0,bg=self.bg_color)

            pop_add_command(label = STR('New record ...'),  command = self.scan_dialog_show,accelerator='Ctrl+N',image = self.ico_record_new,compound='left')
            pop_add_separator()
            pop_add_command(label = STR('Export record ...'), accelerator='Ctrl+E', command = self.record_export,image = self.ico_record_export,compound='left',state=state_on_records)
            pop_add_command(label = STR('Import record ...'), accelerator='Ctrl+I', command = self.record_import,image = self.ico_record_import,compound='left')
            pop_add_command(label = STR('Rename / Repack ...'),accelerator="F5" , command = self.record_repack,image = self.ico_empty,compound='left',state=state_on_records)
            pop_add_command(label = STR('Record Info ...'), accelerator='Alt+Enter', command = self.record_info,image = self.ico_info,compound='left',state=state_on_records)
            pop_add_command(label = STR('Delete record ...'),accelerator="Delete, F8",command = self.delete_action,image = self.ico_record_delete,compound='left',state=state_on_records)
            pop_add_separator()
            pop_add_command(label = STR('New group ...'),accelerator="F7",  command = self.new_group,image = self.ico_group_new,compound='left')
            pop_add_command(label = STR('Remove group ...'),accelerator="Delete" ,  command = self.remove_group,image = self.ico_group_remove,compound='left',state=('disabled','normal')[is_group] )
            pop_add_command(label = STR('Assign record to group ...'),accelerator="F6" ,  command = self.assign_to_group,image = self.ico_group_assign,compound='left',state=('disabled','normal')[is_record and there_are_groups] )
            pop_add_command(label = STR('Remove record from group ...'),  command = self.remove_from_group,image = self.ico_empty,compound='left',state=('disabled','normal')[record_in_group])
            pop_add_separator()
            pop_add_command(label = STR('Rename / Alias name ...'), accelerator='F2', command = self.alias_name,image = self.ico_empty,compound='left',state=state_on_records_or_groups )
            pop_add_separator()
            pop_add_command(label = STR('Show Custom Data ...'), accelerator='Enter', command = self.show_customdata,image = self.ico_empty,compound='left',state=('disabled','normal')[self.item_has_cd(self.tree.focus())])
            pop_add_separator()
            pop_add_command(label = STR('Copy full path'),command = self.clip_copy_full_path_with_file,accelerator='Ctrl+C',state = 'normal' if self.sel_item is not None and self.current_record else 'disabled', image = self.ico_empty,compound='left')
            pop_add_separator()

            any_records = bool(librer_core.records)
            any_records_state = 'normal' if any_records else 'disabled'

            pop_add_command(label = STR('Search ...'),accelerator="Ctrl+F" ,command = self.show_search_dialog,state = any_records_state, image = self.ico_search,compound='left')
            pop_add_command(label = STR('Next search result'),command = self.select_next_search_result,accelerator="F3",state = any_records_state, image = self.ico_empty,compound='left')
            pop_add_command(label = STR('Previous search result'),command = self.select_previous_search_result,accelerator="Shift+F3",state = any_records_state, image = self.ico_empty,compound='left')
            pop_add_separator()
            pop_add_command(label = STR('Clear Search Results'),command = self.clear_search_results, image = self.ico_empty,compound='left',state = 'normal' if self.any_valid_search_results else 'disabled')
            pop_add_separator()
            pop_add_command(label = STR('Open File'),command = self.open_file, accelerator="Ctrl+Enter", image = self.ico_empty,compound='left')
            pop_add_command(label = STR('Open Location'),command = self.open_location, accelerator="Ctrl+Shift+Enter", image = self.ico_empty,compound='left')
            pop_add_separator()
            pop_add_command(label = STR('Unload record data'),command = self.unload_record, accelerator="Backspace", image = self.ico_empty,compound='left',state = 'normal' if is_record_loaded else 'disabled')
            pop_add_command(label = STR('Unload all records data'),command = self.unload_all_recods, accelerator="Ctrl+Backspace", image = self.ico_empty,compound='left',state = any_records_state)
            pop_add_separator()

            pop_add_command(label = STR('Exit'),  command = self.exit ,image = self.ico['exit'],compound='left')

            try:
                pop.tk_popup(event.x_root, event.y_root)
            except Exception as e:
                print(e)

            pop.grab_release()
    def new_group(self):
        self.get_entry_ask_dialog().show(STR('New group'),STR('New group name:'))

        if self.entry_ask_dialog.res_bool:
            res = self.entry_ask_dialog.entry_val.get()
            if res:
                res2=librer_core.create_new_group(res,self.single_group_show)
                if res2:
                    self.info_dialog_on_main.show('Error',res2)
                    self.new_group()
                elif group_item:=self.group_to_item.get(res):
                    self.column_sort(self.tree)
                    self.tree.selection_set(group_item)
                    self.select_and_focus(group_item)
    def remove_group(self):
        tree = self.tree
        item=tree.focus()
        if tree.tag_has(self.GROUP,item):
            previous_visible_items=[
                visible_item for visible_item in self.get_visible_items()
                if visible_item
            ]
            values = tree.item(item,'values')
            if values:
                group=values[0]

            dialog = self.get_simple_question_dialog()
            dialog.show(STR('Delete selected group ?'), STR('group: ') + group + '\n\n' + STR('(Records assigned to group will remain untouched)'))

            if dialog.res_bool:
                group_filenames=tuple(librer_core.groups[group])
                remove_error=librer_core.remove_group(group)
                if remove_error:
                    self.info_dialog_on_main.show(STR('Delete failed.'),remove_error)
                    return

                for record_filename in group_filenames:
                    if record_filename in self.record_filename_to_record:
                        record = self.record_filename_to_record[record_filename]
                        record_item = self.record_to_item[record]
                        self.tree.move(record_item,'',0)
                    else:
                        print(f'zombie record filename: {record_filename}')

                group_item=self.group_to_item.pop(group)
                tree.delete(group_item)
                self.group_to_size_sum.pop(group,None)

                self.clear_search_results()
                self.focus_nearest_tree_item(group_item,previous_visible_items)
    def remove_from_group(self):
        record = self.current_record

        group = librer_core.get_record_group(record)

        res = librer_core.remove_record_from_group(record)
        if res :
            self.info_dialog_on_main.show('Error',res)
        else:
            record_item = self.record_to_item[record]
            self.tree.move(record_item,'',0)

            if group:
                size=record.header.scanned_size
                self.group_to_size_sum[group]-=size
                self.single_group_update_size(group)

            self.clear_search_results()

            self.column_sort(self.tree)
            self.focus_tree_item(self.record_to_item[record])
    @logwrapper
    def assign_to_group(self):
        if self.current_record:
            record = self.current_record
            current = prev_group = librer_core.get_record_group(record)
            #print(f'{current=}')

            values = list(librer_core.groups.keys())
            if not values:
                return

            dial = self.get_assign_to_group_dialog()
            dial.combobox.configure(values=values)

            size=record.header.scanned_size

            if not current:
                if self.last_assign_to_group_group in values:
                    current = self.last_assign_to_group_group
                else:
                    current = values[0]

            dial.show(STR('Assign to group'),STR('Assign record to group:'),current)

            if dial.res_bool:
                group = dial.entry_val.get()

                if group:

                    self.last_assign_to_group_group = group
                    res2=librer_core.assign_new_group(record,group)
                    if res2:
                        self.info_dialog_on_main.show('assign_new_group Error',res2)
                    else:
                        if prev_group:
                            self.group_to_size_sum[current] -= size
                            self.single_group_update_size(current)

                        group_item = self.group_to_item[group]
                        record_item = self.record_to_item[record]
                        self.tree.move(record_item,group_item,0)

                        self.group_to_size_sum[group] += size
                        self.single_group_update_size(group)

                        self.open_item_with_update(group_item)

                        self.clear_search_results()

                        self.column_sort(self.tree)
                        self.focus_tree_item(record_item)
    @logwrapper
    def column_sort_click(self, tree, colname):
        prev_colname,prev_sort_index,prev_is_numeric,prev_reverse,prev_group_code,prev_dir_code,prev_non_dir_code = self.column_sort_last_params
        reverse = not prev_reverse if colname == prev_colname else prev_reverse
        tree.heading(prev_colname, text=self.org_label[prev_colname])

        group_code,dir_code,non_dir_code = (2,1,0) if reverse else (0,1,2)

        sort_index=self.REAL_SORT_COLUMN_INDEX[colname]
        is_numeric=self.REAL_SORT_COLUMN_IS_NUMERIC[colname]
        self.column_sort_last_params=(colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code)
        self.cfg.set(CFG_SORTING,self.column_sort_last_params)

        #print('\npre sort info colname:',colname,'is_numeric',is_numeric,'reverse:',reverse)
        colname_real = self.REAL_SORT_COLUMN[colname]
        #print('colname_real:',colname_real)

        if colname_real in ('data','size','ctime'):
            for record in librer_core.records:
                record.search_items_postroces_and_sort(colname_real,reverse)
            #print(record.search_result)

        self.column_sort(tree)
    def tree_sort_item(self,parent_item):
        tree = self.tree

        colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params

        real_column_to_sort=self.REAL_SORT_COLUMN[colname]

        tlist=[]
        tree_set = tree.set
        tlist_append = tlist.append

        dir_or_dirlink = (self.DIR,self.DIRLINK)

        children = tree.get_children(parent_item)

        #dont sort single item and dummy item
        #if len(children)>1:

        self_GROUP = self.GROUP
        tree_item=tree.item

        self_REAL_SORT_COLUMN_INDEX_colname = self.REAL_SORT_COLUMN_INDEX[colname]

        for item in children:
            values = tree_item(item,'values')

            if not values: #dummy node
                continue

            sortval_org = values[self_REAL_SORT_COLUMN_INDEX_colname]

            if is_numeric:
                try:
                    sortval=int(sortval_org)
                except (TypeError,ValueError):
                    sortval=0
            else:
                sortval=sortval_org

            kind = tree_set(item,'kind')

            code = group_code if kind is self_GROUP else dir_code if kind in dir_or_dirlink else non_dir_code
            tlist_append( ( (code,sortval),item) )

        tlist.sort(reverse=reverse,key=lambda x: x[0])

        if not parent_item:
            parent_item=''

        tree_move = tree.move
        _ = {tree_move(item_temp, parent_item, index) for index,(val_tuple,item_temp) in enumerate(sorted(tlist,reverse=reverse,key=lambda x: x[0]) ) }
        _ = {self.tree_sort_item(item_temp) for (val_tuple,item_temp) in tlist }
    @restore_status_line
    @block_and_log
    def column_sort(self, tree):
        focused_item=tree.focus()
        self.status('Sorting...')
        self.search_result_navigation_order = None
        colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params

        self.column_sort_set_arrow(tree)
        self.tree_sort_item(None)

        tree.update()
        self.visible_items_uptodate=False
        if tree is self.tree and focused_item and tree.exists(focused_item):
            self.focus_tree_item(focused_item)
    def column_sort_set_arrow(self, tree):
        colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params
        tree.heading(colname, text=self.org_label[colname] + ' ' + str('\u25BC' if reverse else '\u25B2') )
    def column_sort_click_results(self, tree, colname):
        prev_colname,prev_sort_index,prev_is_numeric,prev_reverse,prev_group_code,prev_dir_code,prev_non_dir_code = self.column_sort_last_params_results
        reverse = not prev_reverse if colname == prev_colname else prev_reverse
        tree.heading(prev_colname, text=self.org_label[prev_colname])

        group_code,dir_code,non_dir_code = (2,1,0) if reverse else (0,1,2)

        sort_index=self.REAL_SORT_COLUMN_INDEX[colname]
        is_numeric=self.REAL_SORT_COLUMN_IS_NUMERIC[colname]
        self.column_sort_last_params_results=(colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code)
        self.cfg.set(CFG_SORTING_RESULTS,self.column_sort_last_params_results)

        colname_real = self.REAL_SORT_COLUMN[colname]

        self.column_sort_results(tree)
    def tree_sort_item_results(self,parent_item):
        tree = self.results_tree

        colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params_results

        real_column_to_sort=self.REAL_SORT_COLUMN[colname]

        tlist=[]
        tree_set = tree.set
        tlist_append = tlist.append

        dir_or_dirlink = (self.DIR,self.DIRLINK)

        children = tree.get_children(parent_item)

        self_REAL_SORT_COLUMN_INDEX_RESULTS_colname=self.REAL_SORT_COLUMN_INDEX_RESULTS[colname]

        tree_item=tree.item

        for item in children:
            values = tree_item(item,'values')

            sortval_org = values[self_REAL_SORT_COLUMN_INDEX_RESULTS_colname]

            if is_numeric:
                try:
                    sortval=int(sortval_org)
                except (TypeError,ValueError,OverflowError):
                    sortval=0
            else:
                sortval=sortval_org

            tlist_append( ( sortval,item) )

        tlist.sort(reverse=reverse,key=lambda x: x[0])

        #if not parent_item:
        #    parent_item=''

        tree_move = tree.move
        _ = {tree_move(item_temp, parent_item, index) for index,(val_tuple,item_temp) in enumerate(sorted(tlist,reverse=reverse,key=lambda x: x[0]) ) }
    def column_sort_results(self, tree):
        #self.status('Sorting...')
        colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params_results

        self.column_sort_set_arrow_results(tree)

        children = self.results_tree.get_children('')

        for item in children:
            self.tree_sort_item_results(item)

        tree.update()
    def column_sort_set_arrow_results(self, tree):
        colname,sort_index,is_numeric,reverse,group_code,dir_code,non_dir_code = self.column_sort_last_params_results
        tree.heading(colname, text=self.org_label[colname] + ' ' + str('\u25BC' if reverse else '\u25B2') )
    def path_to_scan_set(self,path):
        print('path_to_scan_set',path)

def bind_app_globals(namespace):
    """Refresh module globals after librer.py configures runtime paths."""
    globals().update(namespace)
