import configparser
import sys, os
import psycopg
import PyQt6
from PyQt6.QtWidgets import QMessageBox
from PyQt6.uic import loadUi
from PyQt6 import QtWidgets


class Connect(QtWidgets.QMainWindow):
    def __init__(self, main_win_event):
        super(Connect, self).__init__()
        loadUi("ui/db_connect_win.ui", self)
        self.connect_button.pressed.connect(self.try_to_connect)
        self.settings_button.pressed.connect(self.show_config_window)
        self.setFixedSize(440, 250)
        self.setWindowTitle("Подключение PostgreSQL")
        self.config_window = None
        self.isEnter = False
        self.event_callback = main_win_event
        try:
            config = configparser.ConfigParser()
            with open("last_credentials.ini", "r") as config_file:
                config.read_file(config_file)
            if 'LastCredentials' in config:
                last_username = config['LastCredentials'].get('last_username', '')
            self.user_name_lineEdit.setText(last_username)
        except Exception as e:
            print("Ошибка: " + str(e))


    def try_to_connect(self):
        self.status_info.setText("Подключение")
        self.status_info.setStyleSheet("color: #CCCC00;")
        QtWidgets.QApplication.processEvents()

        config = configparser.ConfigParser()
        config.read("configdb.ini")
        db_name = config.get("Database", "db_name", fallback="")
        db_host = config.get("Database", "db_host", fallback="")
        db_port = config.get("Database", "db_port", fallback="")

        input_user = self.user_name_lineEdit.text()
        input_password = self.user_pass_lineEdit.text()

        try:
            conn = psycopg.connect(dbname=db_name, user=input_user, password=input_password,
                                    host=db_host, port=db_port)
            cursor = conn.cursor()
            cursor.execute('SELECT version()')
            self.status_info.setStyleSheet("color: green;")
            self.status_info.setText("Подключено")
            conn.commit()
            conn.close()
            self.isEnter = True
            self.save_last_credentials(input_user, input_password)
            self.event_callback()
            self.close()

        except Exception as e:  # Обрабатываем конкретные исключения
            self.status_info.setStyleSheet("color: red;")
            self.status_info.setText("Ошибка")
            print("Ошибка: " + str(e))
            return False  # Возвращаем False в случае ошибки

    def save_last_credentials(self, input_user, input_password):
        # Создаем или загружаем файл конфигурации для учетных данных пользователя
        config = configparser.ConfigParser()
        config.read('last_credentials.ini')
        # Сохраняем учетные данные пользователя
        config['LastCredentials'] = {
            'last_username': input_user,
            'last_userpassword': input_password
        }
        # Записываем изменения в файл
        with open('last_credentials.ini', 'w') as configfile:
            config.write(configfile)

        if 'LastCredentials' in config:
            last_username = config['LastCredentials'].get('last_username', '')
            last_userpassword = config['LastCredentials'].get('last_userpassword', '')
            return last_username, last_userpassword
        else:
            return None, None

        print("Last username:", last_username)
        print("Last password:", last_userpassword)
    def show_config_window(self):
        try:
            if not self.config_window:  # Проверяем, было ли уже создано окно настроек
                self.config_window = DBConfig()  # Создаем окно настроек только если оно еще не создано
            self.config_window.show()

        except Exception as e:
            print("Ошибка при открытии окна настроек:", e)


class DBConfig(QtWidgets.QMainWindow):
    def __init__(self):
        super(DBConfig, self).__init__()
        loadUi("ui/config_edit.ui", self)
        self.save_settings_button.pressed.connect(self.save_settings)
        self.setFixedSize(450, 250)
        self.setWindowTitle("Параметры базы данных")
        self.showEvent = self.on_show_event

    def on_show_event(self, event):
        config = configparser.ConfigParser()
        with open("configdb.ini", "r") as config_file:
            config.read_file(config_file)

        db_name = config.get("Database", "db_name", fallback="")
        db_host = config.get("Database", "db_host", fallback="")
        db_port = config.get("Database", "db_port", fallback="")

        self.db_name_lineEdit.setText(db_name)
        self.serv_adress_lineEdit.setText(db_host)
        self.serv_port_lineEdit.setText(db_port)

    def save_settings(self):
        # Получаем данные из пользовательского ввода
        db_name = self.db_name_lineEdit.text()
        db_host = self.serv_adress_lineEdit.text()
        db_port = self.serv_port_lineEdit.text()

        # Проверяем, что все необходимые поля заполнены
        if not db_name or not db_host or not db_port:
            QtWidgets.QMessageBox.warning(self, "Предупреждение", "Пожалуйста, заполните все поля.")
            return

        # Сохраняем настройки подключения к базе данных
        config = configparser.ConfigParser()
        config['Database'] = {
            'db_name': db_name,
            'db_host': db_host,
            'db_port': db_port
        }
        with open('configdb.ini', 'w') as configfile:
            config.write(configfile)

        QtWidgets.QMessageBox.information(self, "Информация", "Настройки успешно сохранены.")
        self.close()


def main():
    app = QtWidgets.QApplication(sys.argv)
    if not os.path.exists("configdb.ini"):
        config_window = DBConfig()
        config_window.show()
    else:
        connect_window = Connect()
        connect_window.show()

    if connect_window:
        app.exec()
        print(connect_window.isEnter)
        return connect_window.isEnter
    else:
        sys.exit(app.exec())
