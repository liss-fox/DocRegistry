import sys, os
from sys import exit
import psycopg
import configparser
from datetime import datetime
import PyQt6
from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtWidgets import QMessageBox, QHeaderView, QTableWidgetItem
from PyQt6.uic import loadUi
from PyQt6.QtCore import QResource, Qt, pyqtSignal
import install
import sql_queries

main_window = None


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        loadUi("ui/main_window.ui", self)
        self.setWindowTitle("Управление базой")
        last_username, last_userpassword = sql_queries.get_last_credentials()
        self.chapter_pushButton_1.pressed.connect(self.input_output_messages)
        self.chapter_pushButton_2.pressed.connect(self.claim_messages)
        # Подключение к базе данных при инициализации окна
        self.conn = sql_queries.connect_to_database()
        if last_username == 'docuser':
            self.chapter_pushButton_3.pressed.connect(self.administator)
            # Проверка таблиц на существование
            sql_queries.checking_tables_exists(self.conn)
        self.user_name_label.setText(last_username)
        self.exit_pushButton.pressed.connect(exit)
        sql_queries.fill_user_combobox(self.conn, "message_directions", self.message_directions_comboBox)
        sql_queries.fill_user_combobox(self.conn, "organizations", self.organizations_comboBox)
        # Настройка UsersAdminPage
        sql_queries.fill_admin_combobox(self.conn, self.tables_comboBox)
        self.tables_comboBox.currentTextChanged.connect(self.administator)
        self.user_info_window = UsersAdminPage(self.conn, self.conn.cursor())
        self.add_new_item_window = ItemsAdminPage(self.conn, self.conn.cursor())
        self.user_info_window.closed.connect(self.administator)
        self.add_new_item_window.closed.connect(self.administator)
        self.create_pushButton.pressed.connect(self.handle_create_pushButton_press)
        self.edit_pushButton.pressed.connect(self.handle_edit_pushButton_press)
        self.delete_pushButton.pressed.connect(self.handle_delete_pushButton_press)
        # Настройка Вход/Исход
        self.add_new_record = CreateNewRecord(self.conn, self.conn.cursor())
        self.add_new_record.closed.connect(self.input_output_messages)
        self.create_pushButton_2.pressed.connect(self.show_add_new_record_window)
        self.filter_pushButton.pressed.connect(self.show_filtered_table)
        self.reset_pushButton.pressed.connect(self.clear_all_filters)
        self.textfilter_lineEdit.textChanged.connect(self.filter_by_content)

        print("Successful initialization")

    def input_output_messages(self):
        self.stackedWidget.setCurrentIndex(3)
        self.header_label.setText("Вход/Исход документов")
        current_date = datetime.now().date()
        self.dateEdit_2.setDate(current_date)
        selected_message_directions = self.message_directions_comboBox.currentText()
        self.show_table("letter_register", self.tableWidget_2)

    def claim_messages(self):
        self.stackedWidget.setCurrentIndex(2)
        self.header_label.setText("Притензии от клиентов")

    def administator(self):
        self.stackedWidget.setCurrentIndex(1)
        self.header_label.setText("Предприятие")
        selected_russian_name = self.tables_comboBox.currentText().strip()
        selected_table = next(
            (key for key, value in sql_queries.russian_names.get("russian_tables_names", {}).items() if
             value == selected_russian_name), None)
        if selected_table:
            self.show_table(selected_table, self.tableWidget)
        else:
            print("Selected table not found.")

    def exit(self):
        exit()

    def show_table(self, table_name, table_widget):
        if table_name == "letter_register":
            table_data, cursor = sql_queries.get_letter_register_data(self.conn)
        else:
            table_data, cursor = sql_queries.get_table_data(table_name, self.conn)
        russian_column_names = sql_queries.russian_names.get("russian_column_names", {})
        table_widget.clear()

        # Устанавливаем количество строк и столбцов в таблице
        table_widget.setRowCount(len(table_data))
        if len(table_data) > 0:
            table_widget.setColumnCount(
                len(table_data[0]))  # Предполагается, что все строки имеют одинаковое количество столбцов

            # Устанавливаем заголовки столбцов с русскими названиями
            for col_index in range(len(table_data[0])):
                column_name = cursor.description[col_index][0]
                russian_name = russian_column_names.get(column_name, column_name)
                table_widget.setHorizontalHeaderItem(col_index, QtWidgets.QTableWidgetItem(russian_name))

            # Заполняем таблицу данными
            for row_index, row_data in enumerate(table_data):
                for col_index, col_data in enumerate(row_data):
                    item = QtWidgets.QTableWidgetItem(str(col_data))
                    table_widget.setItem(row_index, col_index, item)
            try:
                header = table_widget.horizontalHeader()
                header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            except Exception as e:
                print("Ошибка при адаптации таблицы:", e)
            # table_widget.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.ResizeToContents)

        else:
            print("Данные таблицы не обнаружены")

    def show_filtered_table(self):
        try:
            table_widget = self.tableWidget_2
            direction = self.message_directions_comboBox.currentText()
            organization = self.organizations_comboBox.currentText()
            user_date_input_from = self.dateEdit.date().toString("yyyy-MM-dd")
            user_date_input_to = self.dateEdit_2.date().toString("yyyy-MM-dd")

            # Проверяем пустые строки
            direction = direction if direction != '' else None
            organization = organization if organization != '' else None

            table_data, cursor = sql_queries.get_letter_register_data_filtered(self.conn, direction, organization,
                                                                               user_date_input_from, user_date_input_to)
            russian_column_names = sql_queries.russian_names.get("russian_column_names", {})
            table_widget.clear()

            # Устанавливаем количество строк и столбцов в таблице
            table_widget.setRowCount(len(table_data))
            if len(table_data) > 0:
                table_widget.setColumnCount(
                    len(table_data[0]))  # Предполагается, что все строки имеют одинаковое количество столбцов

                # Устанавливаем заголовки столбцов с русскими названиями
                for col_index in range(len(table_data[0])):
                    column_name = cursor.description[col_index][0]
                    russian_name = russian_column_names.get(column_name, column_name)
                    table_widget.setHorizontalHeaderItem(col_index, QtWidgets.QTableWidgetItem(russian_name))

                # Заполняем таблицу данными
                for row_index, row_data in enumerate(table_data):
                    for col_index, col_data in enumerate(row_data):
                        item = QtWidgets.QTableWidgetItem(str(col_data))
                        table_widget.setItem(row_index, col_index, item)
                try:
                    header = table_widget.horizontalHeader()
                    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
                except Exception as e:
                    print("Ошибка при адаптации таблицы:", e)
            else:
                print("Данные таблицы не обнаружены")
        except Exception as e:
            print(f"Ошибка при фильтрации таблицы: {e}")

    def filter_by_content(self):
        table_widget = self.tableWidget_2
        input_text = self.textfilter_lineEdit.text()
        try:
            table_data, cursor = sql_queries.get_table_data_by_content(self.conn, input_text)
            russian_column_names = sql_queries.russian_names.get("russian_column_names", {})
            table_widget.clear()

            # Устанавливаем количество строк и столбцов в таблице
            table_widget.setRowCount(len(table_data))
            if len(table_data) > 0:
                table_widget.setColumnCount(
                    len(table_data[0]))  # Предполагается, что все строки имеют одинаковое количество столбцов

                # Устанавливаем заголовки столбцов с русскими названиями
                for col_index in range(len(table_data[0])):
                    column_name = cursor.description[col_index][0]
                    russian_name = russian_column_names.get(column_name, column_name)
                    table_widget.setHorizontalHeaderItem(col_index, QtWidgets.QTableWidgetItem(russian_name))

                # Заполняем таблицу данными
                for row_index, row_data in enumerate(table_data):
                    for col_index, col_data in enumerate(row_data):
                        item = QtWidgets.QTableWidgetItem(str(col_data))
                        table_widget.setItem(row_index, col_index, item)
                try:
                    header = table_widget.horizontalHeader()
                    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
                except Exception as e:
                    print("Ошибка при адаптации таблицы:", e)
            else:
                print("Данные таблицы не обнаружены")
        except Exception as e:
            print(f"Ошибка при фильтрации таблицы: {e}")

    def clear_all_filters(self):
        self.show_table("letter_register", self.tableWidget_2)

    def handle_create_pushButton_press(self):
        selected_table = self.tables_comboBox.currentText().strip()

        if selected_table == "Пользователи":
            self.show_add_user_window()
        elif selected_table == "Организации":
            self.show_add_organization()
        elif selected_table == "Направления писем":
            self.show_add_message_direction()
        elif selected_table == "Типы писем":
            self.show_add_message_type()

    def handle_edit_pushButton_press(self):
        selected_table = self.tables_comboBox.currentText().strip()

        if selected_table == "Пользователи":
            self.show_edit_user_window()
        elif selected_table == "Организации":
            self.show_add_organization()
        elif selected_table == "Направления писем":
            self.show_add_message_direction()
        elif selected_table == "Типы писем":
            self.show_add_message_type()

    def handle_delete_pushButton_press(self):
        selected_table = self.tables_comboBox.currentText().strip()

        if selected_table == "Пользователи":
            self.delete_selected_user()
        elif selected_table == "Организации":
            self.delete_selected_record(selected_table)
        elif selected_table == "Направления писем":
            self.delete_selected_record(selected_table)
        elif selected_table == "Типы писем":
            self.delete_selected_record(selected_table)

    def show_add_new_record_window(self):
        try:
            if not self.add_new_record:  # Проверяем, было ли уже создано окно настроек
                self.add_new_record = CreateNewRecord(self.conn,
                                                      self.conn.cursor())  # Создаем окно настроек
                self.add_new_record.record_added.connect(self.input_output_messages)
            self.add_new_record.show()
            self.add_new_record.setWindowTitle("Создание новой записи")
            self.add_new_record.content_lineEdit.setText = ""
            self.add_new_record.note_lineEdit.setText = ""

        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)

        self.input_output_messages()

    def show_add_user_window(self):
        try:
            if not self.user_info_window:  # Проверяем, было ли уже создано окно настроек
                self.user_info_window = UsersAdminPage(self.conn,
                                                       self.conn.cursor())  # Создаем окно настроек
            self.user_info_window.show()
            self.user_info_window.setWindowTitle("Создание нового пользователя")
            self.user_info_window.create_button.setText("Создать")
            self.user_info_window.top_label.setText("Создание нового пользователя")


        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)

    def show_edit_user_window(self):
        try:
            if not self.user_info_window:  # Проверяем, было ли уже создано окно настроек
                self.user_info_window = UsersAdminPage(self.conn, self.conn.cursor())  # Создаем окно настроек
            self.user_info_window.show()
            self.user_info_window.setWindowTitle("Изменение данных пользователя")
            self.user_info_window.create_button.setText("Сохранить")
            self.user_info_window.top_label.setText("Изменение данных пользователя")

            selected_row = self.tableWidget.currentRow()
            user_role_item = self.tableWidget.item(selected_row, 0)
            user_name_item = self.tableWidget.item(selected_row, 1)
            user_password_item = self.tableWidget.item(selected_row, 2)

            self.user_info_window.upload_data_for_edit(selected_row, user_role_item, user_name_item, user_password_item)

        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)

    def show_add_organization(self):
        try:
            if not self.add_new_item_window:
                self.add_new_item_window = ItemsAdminPage(self.conn, self.conn.cursor())  # Создаем окно настроек
            self.add_new_item_window.show()
            self.add_new_item_window.setWindowTitle("Добавление организации")
            self.add_new_item_window.top_label.setText("Добавление новой организации")
            self.add_new_item_window.item_lineEdit.setText("")
            self.add_new_item_window.item_lineEdit.setPlaceholderText("ТОО Минеральные воды")
        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)

    def show_add_message_direction(self):
        try:
            if not self.add_new_item_window:
                self.add_new_item_window = ItemsAdminPage(self.conn, self.conn.cursor())  # Создаем окно настроек
            self.add_new_item_window.show()
            self.add_new_item_window.setWindowTitle("Добавление направления писем")
            self.add_new_item_window.top_label.setText("Добавление нового направления")
            self.add_new_item_window.item_lineEdit.setText("")
            self.add_new_item_window.item_lineEdit.setPlaceholderText("Входящие")
        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)

    def show_add_message_type(self):
        try:
            if not self.add_new_item_window:
                self.add_new_item_window = ItemsAdminPage(self.conn, self.conn.cursor())  # Создаем окно настроек
            self.add_new_item_window.show()
            self.add_new_item_window.setWindowTitle("Добавление типа писем")
            self.add_new_item_window.top_label.setText("Добавление нового типа писем")
            self.add_new_item_window.item_lineEdit.setText("")
            self.add_new_item_window.item_lineEdit.setPlaceholderText("Информационные")
        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)

    def delete_selected_user(self):
        selected_row = self.tableWidget.currentRow()
        user_role_item = self.tableWidget.item(selected_row, 0)
        try:
            if user_role_item is not None:
                # Получаем текст из элемента таблицы (имя пользователя)
                user_role = user_role_item.text()
                # Создаем QMessageBox с вопросом пользователю
                dlg = QMessageBox(self)
                dlg.setWindowTitle("Подтверждение")
                dlg.setTextFormat(Qt.TextFormat.PlainText)
                dlg.setText("Вы уверены, что хотите удалить пользователя?")
                dlg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                dlg.setIcon(QMessageBox.Icon.Question)
                button = dlg.exec()
                if button == QMessageBox.StandardButton.Yes:  # Если пользователь ответил "Да"
                    sql_queries.delete_user_query(self.conn, user_role)
                    QtWidgets.QMessageBox.information(None, "Информация", "Пользователь успешно удален.")
                    self.administator()
                else:  # Если пользователь ответил "Нет" или закрыл MessageBox
                    QtWidgets.QMessageBox.information(None, "Информация", "Удаление пользователя отменено.")
            else:
                QtWidgets.QMessageBox.warning(None, "Предупреждение", "Пожалуйста, выберите пользователя для удаления.")
        except Exception as e:
            error_message = "Ошибка при выполнении SQL-запроса: " + str(e)
            print(error_message)
            QtWidgets.QMessageBox.warning(None, "Ошибка", error_message)

    def delete_selected_record(self, selected_table):
        selected_row = self.tableWidget.currentRow()
        record_id_item = self.tableWidget.item(selected_row, 0)
        try:
            if record_id_item is not None:
                record_id = record_id_item.text()
                # Создаем QMessageBox с вопросом пользователю
                dlg = QMessageBox(self)
                dlg.setWindowTitle("Подтверждение")
                dlg.setTextFormat(Qt.TextFormat.PlainText)
                dlg.setText("Вы уверены, что хотите удалить запись?")
                dlg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                dlg.setIcon(QMessageBox.Icon.Question)
                button = dlg.exec()
                if button == QMessageBox.StandardButton.Yes:  # Если пользователь ответил "Да"
                    sql_queries.delete_admin_record(self.conn, selected_table, record_id)
                    QtWidgets.QMessageBox.information(None, "Информация", "Пользователь успешно удален.")
                    self.administator()
                else:  # Если пользователь ответил "Нет" или закрыл MessageBox
                    QtWidgets.QMessageBox.information(None, "Информация", "Удаление записи отменено.")
            else:
                QtWidgets.QMessageBox.warning(None, "Предупреждение", "Пожалуйста, выберите запись для удаления.")

        except Exception as e:
            error_message = "Ошибка при выполнении SQL-запроса: " + str(e)
            print(error_message)
            QtWidgets.QMessageBox.warning(None, "Ошибка", error_message)


class UsersAdminPage(QtWidgets.QMainWindow):
    closed = pyqtSignal()

    def __init__(self, conn, cursor):
        super(UsersAdminPage, self).__init__()
        loadUi("ui/administrator_create_win.ui", self)
        self.setFixedSize(450, 250)
        self.conn = conn
        self.cursor = cursor
        self.create_button.pressed.connect(self.handle_create_button_press)  # Привязываем метод к нажатию на кнопку

    def closeEvent(self, event):
        # Отправляем сигнал при закрытии окна
        self.closed.emit()
        super().closeEvent(event)

    def handle_create_button_press(self):
        try:
            if self.windowTitle() == "Создание нового пользователя":
                self.create_new_user()
            elif self.windowTitle() == "Изменение данных пользователя":
                self.edit_old_user()
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Ошибка", str(e))

    def create_new_user(self):
        user_role_input = self.user_login_lineEdit.text().lower()
        print(user_role_input)
        user_name_input = self.user_name_lineEdit.text()
        user_password_input = self.user_password_lineEdit.text()

        if not user_role_input or not user_name_input or not user_password_input:
            QtWidgets.QMessageBox.warning(self, "Предупреждение", "Пожалуйста, заполните все поля.")
            return

        try:
            sql_queries.create_new_user_query(self.conn, user_role_input, user_name_input, user_password_input)
            QtWidgets.QMessageBox.information(self, "Информация", "Настройки успешно сохранены.")
            self.close()

        except Exception as e:  # Обрабатываем конкретные исключения
            QtWidgets.QMessageBox.warning(self, "Предупреждение", str(e))
            print("Ошибка: " + str(e))

    def upload_data_for_edit(self, selected_row, user_role_item, user_name_item, user_password_item):

        if selected_row == -1:
            QtWidgets.QMessageBox.warning(None, "Предупреждение", "Пожалуйста, выберите строку.")
            self.close()
            return None

        if user_role_item is not None:
            user_role_input = user_role_item.text()
            self.user_login_lineEdit.setText(user_role_input)
            self.user_login_lineEdit.setReadOnly(True)

        if user_name_item is not None:
            user_name_input = user_name_item.text()
            self.user_name_lineEdit.setText(user_name_input)

        if user_password_item is not None:
            user_password_input = user_password_item.text()
            self.user_password_lineEdit.setText(user_password_input)

    def edit_old_user(self):
        user_role_input = self.user_login_lineEdit.text()
        user_name_input = self.user_name_lineEdit.text()
        user_password_input = self.user_password_lineEdit.text()

        if not user_role_input or not user_name_input or not user_password_input:
            QtWidgets.QMessageBox.warning(self, "Предупреждение", "Пожалуйста, заполните все поля.")
            return

        try:
            sql_queries.edit_old_user_query(self.conn, user_role_input, user_name_input, user_password_input)
            QtWidgets.QMessageBox.information(self, "Информация", "Настройки успешно сохранены.")
            self.close()

        except Exception as e:  # Обрабатываем конкретные исключения
            QtWidgets.QMessageBox.warning(self, "Предупреждение", str(e))
            print("Ошибка: " + str(e))


class ItemsAdminPage(QtWidgets.QMainWindow):
    closed = pyqtSignal()

    def __init__(self, conn, cursor):
        super(ItemsAdminPage, self).__init__()
        loadUi("ui/administrator_create_item_win.ui", self)
        self.setFixedSize(450, 175)
        self.conn = conn
        self.cursor = cursor
        self.create_button.pressed.connect(self.handle_create_button_press)

    def closeEvent(self, event):
        # Отправляем сигнал при закрытии окна
        self.closed.emit()
        super().closeEvent(event)

    def handle_create_button_press(self):
        user_input = self.item_lineEdit.text()
        if not user_input:
            QtWidgets.QMessageBox.warning(self, "Предупреждение", "Пожалуйста, заполните все поля.")
            return

        try:
            table_name = ""
            if self.windowTitle() == "Добавление организации":
                table_name = "organizations"
            elif self.windowTitle() == "Добавление направления писем":
                table_name = "message_directions"
            elif self.windowTitle() == "Добавление типа писем":
                table_name = "message_types"

            if table_name:
                sql_queries.add_new_record(self.conn, table_name, user_input)
                QtWidgets.QMessageBox.information(self, "Информация", "Настройки успешно сохранены.")
                self.close()

        except Exception as e:  # Обрабатываем конкретные исключения
            QtWidgets.QMessageBox.warning(self, "Предупреждение", str(e))
            print("Ошибка: " + str(e))


class CreateNewRecord(QtWidgets.QMainWindow):
    closed = pyqtSignal()

    def __init__(self, conn, cursor):
        super(CreateNewRecord, self).__init__()
        loadUi("ui/user_create_new_record.ui", self)
        self.setFixedSize(420, 380)
        self.conn = conn
        self.cursor = cursor
        sql_queries.fill_user_combobox(self.conn, "message_directions", self.direction_comboBox)
        sql_queries.fill_user_combobox(self.conn, "organizations", self.organization_comboBox)
        sql_queries.fill_user_combobox(self.conn, "message_types", self.type_comboBox)
        current_date = datetime.now().date()
        self.date_edit.setDate(current_date)
        self.create_button.pressed.connect(self.add_new_record)

    def closeEvent(self, event):
        # Отправляем сигнал при закрытии окна
        self.closed.emit()
        super().closeEvent(event)

    def add_new_record(self):
        try:
            user_input_content = self.content_lineEdit.text()
            user_date_input = self.date_edit.date().toString("yyyy-MM-dd")  # Преобразование даты для SQL
            user_direction_id = self.direction_comboBox.currentData()  # Получаем id, а не текст
            user_organization_id = self.organization_comboBox.currentData()  # Получаем id
            user_type_id = self.type_comboBox.currentData()  # Получаем id
            user_comment = self.note_lineEdit.text()

            if not user_input_content or not user_direction_id or not user_organization_id or not user_type_id:
                QtWidgets.QMessageBox.warning(self, "Предупреждение", "Пожалуйста, заполните все поля.")
                return

            sql_queries.insert_record(self.conn, user_direction_id, user_organization_id, user_type_id,
                                      user_input_content, user_comment, user_date_input)
            QtWidgets.QMessageBox.information(self, "Информация", "Запись успешно сохранена.")
            print("Запись добавлена, излучаем сигнал...")  # Отладочное сообщение
            self.close()

        except Exception as e:  # Обрабатываем конкретные исключения
            QtWidgets.QMessageBox.warning(self, "Предупреждение", str(e))
            print("Ошибка: " + str(e))


class NumericTableWidgetItem(QTableWidgetItem):  # класс для правильной сортировки в таблице
    def __lt__(self, other):
        # Проверяем, являются ли значения числовыми
        try:
            return float(self.text()) < float(other.text())
        except ValueError:
            return super().__lt__(other)


def main():
    app = QtWidgets.QApplication(sys.argv)

    connect_window = install.Connect(connect_Success)
    connect_window.show()

    sys.exit(app.exec())


def connect_Success():
    global main_window
    main_window = MainWindow()
    main_window.show()


if __name__ == '__main__':
    main()
