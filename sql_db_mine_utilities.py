# -*- coding: utf-8 -*-
# Created on : 30/11/2024, 10:10:24 pm
# Author     : Grant Pearson, Eureka Technology Limited

import os
import sys
import configparser
import zipfile
from configparser import ConfigParser
from enum import Enum
from urllib.parse import urlsplit
from PIL import Image
import importlib.util
from qgis.core import QgsFeature
from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtGui import (
    QIcon, QPixmap, QImage)
from qgis.PyQt.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QListWidgetItem, QLabel)

APP_NAME = "SQLDBMine"
DATABASES = ["mysql", "mariadb",
             "mssql",
             "oracle",
             "postgres", "redshift",
             "sqlite", "gpkg",
             "odbc"]
FILESOURCES = ["sqlite", "gpkg",
               "csv"]
MINE_LAYER_PREFIX = 'db_mine_'
MAX_ROWS = 1000
STYLESHEET = \
    "QToolButton {" \
    " background-color: #eff0f1; color: black; margin: 1px;" \
    " border-style: outset; border-width: 1px; border-radius: 6px; "\
    " border-left-color: darkgray;" \
    " border-top-color: darkgray;" \
    " border-right-color: black;" \
    " border-bottom-color: black} " \
    "QToolButton:hover {background-color: white; " \
    " border-style: inset; border-width: 2px; border-radius: 6px;" \
    " border-left-color: darkgray;" \
    " border-top-color: darkgray;" \
    " border-right-color: black;" \
    " border-bottom-color: black} " \
    "QToolButton:pressed {background-color: #c4c8cc;" \
    " border-style: inset; border-width: 2px; border-radius: 6px;" \
    " border-left-color: black;" \
    " border-top-color: black;" \
    " border-right-color: lightgray;" \
    " border-bottom-color: lightgray;} " \
    "QPushButton {" \
    " background-color: #eff0f1; color: black; margin: 5px;" \
    " border-style: outset; border-width: 2px; border-radius: 6px; "\
    " border-left-color: darkgray;" \
    " border-top-color: darkgray;" \
    " border-right-color: black;" \
    " border-bottom-color: black;" \
    " min-width: 90px;" \
    " font: Semibold 14px;" \
    " padding: 4px;} " \
    "QPushButton:hover {background-color: white; " \
    " border-style: inset; border-width: 2px; border-radius: 6px;" \
    " border-left-color: darkgray;" \
    " border-top-color: darkgray;" \
    " border-right-color: black;" \
    " border-bottom-color: black} " \
    "QPushButton:pressed {background-color: #c4c8cc;" \
    " border-style: inset; border-width: 2px; border-radius: 6px;" \
    " border-left-color: black;" \
    " border-top-color: black;" \
    " border-right-color: lightgray;" \
    " border-bottom-color: lightgray;} " \
    "QLineEdit {background-color: white; color: black; } " \
    "QLabel {color: black; } " \
    "QMainWindow {background-color: #e0ffe1;} " \
    "QMessageBox {background-color: #e0ffe1;} " \
    "QDialog {background-color: #e0ffe1;} "


# attempt to import Python database modules
try:
    from sqlalchemy.orm import Session
    from sqlalchemy import (
        create_engine, select,
        MetaData, Table, Column, tuple_, or_, and_,
        String,
        DateTime, Date, Time,
        Integer, Double, Float)
    from sqlalchemy import __version__ as sqlalchemyVersion
    HAS_ALCHEMY = True
except ImportError:
    HAS_ALCHEMY = False
if importlib.util.find_spec("mariadb"):
    HAS_MARIADB = True
    HAS_MYSQL = False
    HAS_PYMYSQL = False
else:
    HAS_MARIADB = False
    if importlib.util.find_spec("MySQLdb"):
        HAS_MYSQL = True
        HAS_PYMYSQL = False
    else:
        HAS_MYSQL = False
        if importlib.util.find_spec("pymysql"):
            HAS_PYMYSQL = True
        else:
            HAS_PYMYSQL = False
if importlib.util.find_spec("sqlite3"):
    HAS_SQLITE = True
else:
    HAS_SQLITE = False
if importlib.util.find_spec("pymssql"):
    HAS_MSSQL = True
else:
    HAS_MSSQL = False
if importlib.util.find_spec("oracledb"):
    HAS_ORACLE = True
else:
    HAS_ORACLE = False
if importlib.util.find_spec("psycopg3"):
    HAS_PG3 = True
    HAS_PG2 = False
else:
    HAS_PG3 = False
    if importlib.util.find_spec("psycopg2"):
        HAS_PG2 = True
    else:
        HAS_PG2 = False
if importlib.util.find_spec("pyodbc") or importlib.util.find_spec("pypyodbc"):
    HAS_ODBC = True
else:
    HAS_ODBC = False


class SourceConfig():
    """ Class to store layer database source connection details.
    """
    """'Type' definition for database server connections.
    To avoid warning of "Possible hardcoded ?: 'None'":
        'username' is translated to 'u'
        'password' is translated to 'p'
    """
    sourceConfig = {
        "databasetype": None,
        "u": None,
        "p": None,
        "hostname": None,
        "port": None,
        "databasename": None,
        "tablename": None,
        "path": None
    }

    def __init__(self):
        pass
    # /__init__

    def __str__(self):
        return f'{self.sourceConfig}'
    # /__str__

    # set a key value
    def setKey(self, key, value):
        k = Utilities.lowerCase(key)
        if k.endswith('type'):
            tp = ('databasetype', value)
            self.sourceConfig.__setitem__(*tp)
        if k.startswith('user') or k == 'usr':
            tp = ('u', value)
            self.sourceConfig.__setitem__(*tp)
        if k.startswith('pass') or k == 'pwd':
            tp = ('p', value)
            self.sourceConfig.__setitem__(*tp)
        if k.startswith('host') or k.startswith('server') or k == 'dsn':
            tp = ('hostname', value)
            self.sourceConfig.__setitem__(*tp)
        if k.startswith('port'):
            tp = ('port', value)
            self.sourceConfig.__setitem__(*tp)
        if k == 'database' or k == 'databasename' or \
           k.startswith('schema') or k.startswith('db'):
            tp = ('databasename', value)
            self.sourceConfig.__setitem__(*tp)
        if k.startswith('table') or k.startswith('view'):
            tp = ('tablename', value)
            self.sourceConfig.__setitem__(*tp)
        if k.startswith('uri') or k.endswith('path'):
            tp = ('path', value)
            self.sourceConfig.__setitem__(*tp)
    # /setKey

    # return the key value
    def get(self, key):
        if key is None:
            return None
        if key == 'username':
            return self.sourceConfig.get('u')
        if key == 'password':
            return self.sourceConfig.get('p')
        return self.sourceConfig.get(key)
    # /get

    def getConfig(self):
        return self.sourceConfig
    # /getConfig

    # clear all key values
    def clearAll(self):
        self.setKey("databasetype", None)
        self.setKey("username", None)
        self.setKey("password", None)
        self.setKey("hostname", None)
        self.setKey("port", None)
        self.setKey("databasename", None)
        self.setKey("tablename", None)
        self.setKey("path", None)
    # /clearAll
# /SourceConfig


class BaseTable:
    """Base class to define query table class
    """

    def base_function(self):
        pass


class RelationItems(QListWidgetItem):
    """Extension of QListWidgetItem to contain relationship definitions.
    """

    def __init__(self, primaryLayer, primaryField1, primaryField2,
                 refLayer, refField1, refField2, list):
        super(RelationItems, self).__init__(list)
        self.primaryLayer = primaryLayer
        self.primaryField1 = primaryField1
        self.primaryField2 = primaryField2
        self.refLayer = refLayer
        self.refField1 = refField1
        self.refField2 = refField2
        super().setText(self.text())
        # print(f'RelationItems = {self.text()}')
    # /__init__

    def __str__(self):
        return self.text()
    # /__str__

    def primaryLayer(self):
        return self.primaryLayer
    # /primaryLayer

    def primaryField1(self):
        return self.primaryField1
    # /primaryField1

    def primaryField2(self):
        return self.primaryField2
    # /primaryField2

    def refLayer(self):
        return self.refLayer
    # /refLayer

    def refField1(self):
        return self.refField1
    # /refField1

    def refField2(self):
        return self.refField2
    # /refField2

    def text(self):
        if self.primaryField2 is None:
            return f'({self.primaryField1}) > {self.refLayer}({self.refField1})'
        return f'({self.primaryField1},{self.primaryField2}) > ' \
               f'{self.refLayer}({self.refField1},{self.refField2})'
    # /text
# /RelationItems


class MessageBoxes(Enum):
    NONE = 0
    INFORMATION = 1
    WARNING = 2
    QUESTION = 4
    CRITICAL = 8
    ERROR = 8

    def messageBox(parent, style, title, message, icon=None):
        """Display a message box.
        :param type: Message box type from MessageBoxes.INFORMATION,
         MessageBoxes.WARNING, MessageBoxes.CRITICAL
        :type type: int

        :param parent: Parent application window or dialog.
        :type parent: QtWidget

        :param title: Message box title.
        :type title: str

        :param message: Message text.
        :type message: str
        """
        QApplication.restoreOverrideCursor()
        msgBox = QMessageBox(parent)
        lines = message.count('<br>')
        if lines > 10:
            w = msgBox.findChild(QLabel, "qt_msgbox_label").width()
            w = int(w + (w * lines / 100))
            msgBox.findChild(QLabel, "qt_msgbox_label").setFixedWidth(w)
        question = False
        if icon:
            msgBox.setIconPixmap(icon)
        else:
            match style:
                case MessageBoxes.INFORMATION:
                    msgBox.setIcon(QMessageBox.Icon.Information)
                case MessageBoxes.WARNING:
                    msgBox.setIcon(QMessageBox.Icon.Warning)
                case MessageBoxes.CRITICAL:
                    msgBox.setIcon(QMessageBox.Icon.Critical)
                case MessageBoxes.QUESTION:
                    msgBox.setIcon(QMessageBox.Icon.Question)
                    question = True
                case _:
                    msgBox.setIcon(QMessageBox.Icon.NoIcon)
        if question:
            msgBox.setStandardButtons(
                QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.No)
            msgBox.setDefaultButton(QMessageBox.StandardButton.Ok)
            msgBox.setEscapeButton(QMessageBox.StandardButton.No)
        else:
            msgBox.setStandardButtons(QMessageBox.StandardButton.Ok)
            msgBox.setDefaultButton(QMessageBox.StandardButton.Ok)
            msgBox.setEscapeButton(QMessageBox.StandardButton.Ok)
        msgBox.setText(message)
        msgBox.setWindowTitle(title)
        returnValue = msgBox.exec()
        return (returnValue == QMessageBox.StandardButton.Ok)
    # /messageBox

    def translate(message):
        """Get the translation for a string using Qt translation API.
        :param message: Text message for translation.
        :type message: str, QString

        :returns: Translated version of message.
        :rtype: QString
        """
        # noinspection PyTypeChecker,PyArgumentList,PyCallByClass
        return QCoreApplication.translate(APP_NAME, message)
    # /translate
# /MessageBoxes


class Utilities():
    def stylesheet():
        return STYLESHEET
    # /stylesheet

    def maxRows():
        return MAX_ROWS
    # /maxRows

    def getAppname(parent):
        if isinstance(parent, QMainWindow):
            return parent.getAppname()
        else:
            return parent.parent.getAppname()
    # /getAppname

    def getApptitle(parent):
        if isinstance(parent, QMainWindow):
            return Utilities.getMetadata(
                parent.metadata, 'general', 'name')
        else:
            return Utilities.getMetadata(
                parent.parent.metadata, 'general', 'name')
    # /getApptitle

    def readMetadata(parent):
        metaName = 'metadata.txt'
        infoName = 'metainfo.txt'
        metadata = ConfigParser()
        if os.path.isfile(metaName):
            file = open(metaName, 'r', newline='', encoding="utf-8-sig")
            Utilities.readMetadataFile(metadata, file)
            file.close()
            file = open(infoName, 'r', newline='', encoding="utf-8-sig")
            Utilities.readMetadataFile(metadata, file)
            file.close()
        else:
            try:
                (root, ext) = os.path.split(__file__)
                (file, ext) = os.path.splitext(root)
                if ext == '.zip' or ext == '.pyz':
                    with zipfile.ZipFile(root, 'r') as zip:
                        file = zip.open(metaName, 'r')
                        Utilities.readMetadataFile(metadata, file)
                        file.close()
                        file = zip.open(infoName, 'r')
                        Utilities.readMetadataFile(metadata, file)
                        file.close()
                else:
                    (root, f) = os.path.split(__file__)
                    file = open(os.path.join(root, metaName), 'rt')
                    Utilities.readMetadataFile(metadata, file)
                    file.close()
                    file = open(os.path.join(root, infoName), 'rt')
                    Utilities.readMetadataFile(metadata, file)
                    file.close()
            except IOError as err:
                print(f'Failed to open file: {metaName} and {infoName}'
                      f'\n{err}')
        return metadata
    # /readMetadata

    def readMetadataFile(metadata, metaFile):
        try:
            text = metaFile.read()
            if isinstance(text, bytes):
                metadata.read_string(
                    text.decode('utf-8-sig').replace('\n ', '<br> '))
            else:
                metadata.read_string(
                    text.replace('\n ', '<br> '))
        except IOError as err:
            print('Failed to read metadata file:'
                  f'\n{err}')
    # /readMetadataFile

    def getMetadata(metadata, section='DEFAULT', key=None):
        if metadata and key:
            try:
                value = metadata.get(section, key)
            except (configparser.NoSectionError, configparser.NoOptionError):
                return ''
            if value:
                return value
            else:
                return ''
        return ''
    # /getMetadata

    def getPixmap(filename):
        if filename:
            (root, file) = os.path.split(__file__)
            path = os.path.join(root, filename)
            if os.path.isfile(path):
                pixmap = QPixmap(path)
                return pixmap
            else:
                try:
                    (root, ext) = os.path.split(__file__)
                    (file, ext) = os.path.splitext(root)
                    if ext == '.zip' or ext == '.pyz':
                        with zipfile.ZipFile(root, 'r') as zip:
                            iconFile = zip.open(filename)
                            image = Image.open(iconFile)
                            image = image.convert("RGBA")
                            data = image.tobytes("raw", "BGRA")
                            qim = QImage(data, image.width, image.height,
                                         QImage.Format.Format_ARGB32)
                            image.close()
                            iconFile.close()
                            pixmap = QPixmap.fromImage(qim)
                            return pixmap
                except (IOError, AttributeError, TypeError) as err:
                    print(f'Failed to open file: {filename}'
                          f'\n{err}')
        return None
    # /getPixmap

    def getIcon(filename):
        if filename:
            (root, file) = os.path.split(__file__)
            path = os.path.join(root, filename)
            if os.path.isfile(path):
                icon = QIcon(path)
                return icon
            else:
                try:
                    (root, ext) = os.path.split(__file__)
                    (file, ext) = os.path.splitext(root)
                    if ext == '.zip' or ext == '.pyz':
                        with zipfile.ZipFile(root, 'r') as zip:
                            iconFile = zip.open(filename)
                            image = Image.open(iconFile)
                            image = image.convert("RGBA")
                            data = image.tobytes("raw", "BGRA")
                            qim = QImage(data, image.width, image.height,
                                         QImage.Format.Format_ARGB32)
                            image.close()
                            iconFile.close()
                            pixmap = QPixmap.fromImage(qim)
                            icon = QIcon(pixmap)
                            return icon
                except (IOError, AttributeError, TypeError) as err:
                    print(f'Failed to open file: {filename}'
                          f'\n{err}')
        return None
    # /getIcon

    def findFirst(iterable=None, condition=lambda x: True):
        """
        Returns the first item in the `iterable` that
        satisfies the `condition`.

        If the condition is not given, returns the first item of the iterable.

        >>> first( (1,2,3), condition=lambda x: x % 2 == 0)
        2
        >>> first(range(3, 100))
        3
        """
        if iterable:
            if condition:
                try:
                    return next(x for x in iterable if condition(x))
                except StopIteration:
                    pass
            else:
                return iterable[0]
        return None
    # /findFirst

    def stripDelimiters(text):
        """Strip enclosing brackets and delimiters from string.
        :param text: Original string that may be be delimited.
        :type text: str

        :returns: String with outside brackets and quotes removed.
        :rtype: str
        """
        t = text
        if len(t) > 1:
            if t[0] == '(' and t[len(text) - 1] == ')':
                t = t.lstrip('(').rstrip(')')
            t = t.lstrip('"\'').rstrip('"\'')
        return t
    # /stripDelimiters

    def lowerCase(text):
        """Convert string to lower case.
        :param text: Original string
        :type text: str

        :returns: String converted to to lower case
        :rtype: str
        """
        if text is None:
            return None
        return text.lower()
    # /lowerCase

    def upperCase(text):
        """Convert string to upper case.
        :param text: Original string
        :type text: str

        :returns: String converted to to upper case
        :rtype: str
        """
        if text is None:
            return None
        return text.upper()
    # /upperCase

    def getAlchemyVersion():
        """Get version of sqlalchemy installed

        :returns: Version description of sqlalchemy.
        :rtype: Str
        """
        if HAS_ALCHEMY:
            return sqlalchemyVersion
        return "None"
    # /getAlchemyVersion

    def isDatabase(storageType):
        """Test if a layer source type is a supported database
        :param storageType: Data source database type.
        :type storageType: str, QString

        :returns: True if database source type is supported.
        :rtype: Boolean
        """
        if storageType:
            if storageType.lower() in DATABASES:
                return True
        return False
    # /isDatabase

    def isFileSource(storageType):
        """Test if a layer source type is a supported database
        :param storageType: Data source database type.
        :type storageType: str, QString

        :returns: True if database source type is supported.
        :rtype: Boolean
        """
        if storageType:
            if storageType.lower() in FILESOURCES:
                return True
        return False
    # /isFileSource

    def extractSourceURI(storageType, uriComponents):
        """Extract database source connection information from a
        vector layer source URI
        :param storageType: Data source database type.
        :type storageType: str, QString

        :param uriComponents: Data source database URI components.
        :type uriComponents: QVariantMap

        :returns: layer source URI split into connection components.
        :rtype: SourceConfig
        """
        # print(f'extractSourceURI\nuriComponents:\n\t{uriComponents}')
        if uriComponents:
            # print(f'storageType={storageType} : '
            #       'isDatabase={Utilities.isDatabase(storageType)}')
            if Utilities.isDatabase(storageType):
                if storageType.lower() == "odbc":
                    return Utilities.extractODBCSourceURI(
                        storageType, uriComponents)
                else:
                    return Utilities.extractDatabaseSourceURI(
                        storageType, uriComponents)
            elif Utilities.isFileSource(storageType):
                return Utilities.extractFileSourceURI(
                    storageType, uriComponents)
        sourceConfig = SourceConfig()
        sourceConfig.clearAll()
        sourceConfig.setKey('databasetype', storageType)
        return sourceConfig
    # /extractSourceURI

    def extractODBCSourceURI(storageType, uriComponents):
        """Extract database source connection information from a
        ODBC layer source URI
        :param storageType: Data source database type.
        :type storageType: str, QString

        :param uriComponents: Data source database URI components.
        :type uriComponents: QVariantMap

        :returns: layer source URI split into connection components.
        :rtype: SourceConfig
        """
        sourceConfig = SourceConfig()
        sourceConfig.clearAll()
        sourceConfig.setKey('databasetype', storageType)
        urlParts = urlsplit(uriComponents["path"])
        username = None
        password = None
        path = uriComponents['databaseName']
        if path is None:
            path = urlParts.path
        sourceConfig.setKey('path', path)
        if path:
            sep = path.find('@')
            length = len(path)
            if sep == 0:
                path = path[1:length]
            elif sep > 0:
                authentication = path[0:sep]
                path = path[sep + 1:length]
                sep = authentication.find('/')
                length = len(authentication)
                if sep == 0:
                    username = authentication[1:length]
                elif sep > 0:
                    username = authentication[0:sep]
                    password = authentication[sep + 1:length]
        sourceConfig.setKey('username', username)
        sourceConfig.setKey('password', password)
        sourceConfig.setKey('databasename', path)
        tableName = uriComponents['layerName']
        sourceConfig.setKey('tablename', tableName)
        if urlParts.hostname:
            sourceConfig.setKey('hostname', urlParts.hostname)
        if urlParts.port:
            sourceConfig.setKey('port', urlParts.port)
        return sourceConfig
    # /extractODBCSourceURI

    def extractDatabaseSourceURI(storageType, uriComponents):
        """Extract database source connection information from a
        database layer source URI
        :param storageType: Data source database type.
        :type storageType: str, QString

        :param uriComponents: Data source database URI components.
        :type uriComponents: QVariantMap

        :returns: layer source URI split into connection components.
        :rtype: SourceConfig
        """
        sourceConfig = SourceConfig()
        sourceConfig.clearAll()
        sourceConfig.setKey('databasetype', storageType)
        if Utilities.isFileSource(storageType):
            databaseName = uriComponents['path']
            sourceConfig.setKey('databasename', databaseName)
            tableName = uriComponents['layerName']
            sourceConfig.setKey('tablename', tableName)
        else:
            databaseName = uriComponents['databaseName']
            sourceConfig.setKey('databasename', databaseName)
        urlParts = urlsplit(uriComponents["path"])
        path = urlParts.path
        sourceConfig.setKey('path', path)
        if urlParts.username:
            sourceConfig.setKey('username', urlParts.username)
        if urlParts.password:
            sourceConfig.setKey('password', urlParts.password)
        if urlParts.hostname:
            sourceConfig.setKey('hostname', urlParts.hostname)
        if urlParts.port:
            sourceConfig.setKey('port', urlParts.port)
        else:
            sourceConfig.setKey(
                'port', Utilities.defaultPort(Utilities.lowerCase(storageType)))
        components = path.split(',')
        for component in components:
            if component.find('=') > 0:
                c = component.split('=', 1)
                sourceConfig.setKey(c[0], c[1])
        return sourceConfig
    # /extractDatabaseSourceURI

    def extractFileSourceURI(storageType, uriComponents):
        """Extract database source connection information from a
        file source URI
        :param storageType: Data source database type.
        :type storageType: str, QString

        :param uriComponents: Data source database URI components.
        :type uriComponents: QVariantMap

        :returns: layer source URI split into connection components.
        :rtype: SourceConfig
        """
        sourceConfig = SourceConfig()
        sourceConfig.clearAll()
        sourceConfig.setKey('databasetype', storageType)
        databaseName = uriComponents['path']
        sourceConfig.setKey('databasename', databaseName)
        urlParts = urlsplit(uriComponents["path"])
        path = urlParts.path
        sourceConfig.setKey('path', path)
        return sourceConfig
    # /extractFileSourceURI

    def defaultPort(storageType):
        """Get default port number for database tcp connection.
        :param storageType: Storage database type.
        :type storageType: str

        :returns: Default port number for database type.
        :rtype: str
        """
        if storageType == "mysql":
            return '3306'
        if storageType == "mariadb":
            return '3306'
        if storageType == "mssql":
            return '1433'
        if storageType == "oracle":
            return '1521'
        if storageType == "postgres":
            return '5432'
        if storageType == "redshift":
            return '5439'
        return None
    # /defaultPort

    def queryFieldList(fields):
        """Get list of table fields for SQL SELECT statement
        and allows some formatting of date and numeric type fields for
        attribute table compatibility
        :param fields: List of attribute fields for layer.
        :type fields: QgsFields

        :returns: Comma delimited list of field names with aliases of
        converted fields.
        :rtype: str
        """
        # get attribute fields
        # print('Fields:')
        queryFields = None
        for field in fields:
            name = field.name()
            indx = fields.indexOf(name)
            if fields.fieldOrigin(indx) == fields.OriginProvider:
                # print(f'Field: {field}')
                fieldType = Utilities.lowerCase(field.typeName())
                isNumber = fieldType == 'real' \
                    or fieldType == 'double' \
                    or fieldType.startswith('float')
                if fieldType == 'datetime':
                    if queryFields:
                        queryFields = f'{queryFields}, date_format(' \
                            f'{field.name()}, "%Y-%m-%dT%H:%i:%s.%f") ' \
                            f'{field.name()}'
                    else:
                        queryFields = 'date_format(' \
                            f'{field.name()}, "%Y-%m-%dT%H:%i:%s.%f") ' \
                            f'{field.name()}'
                elif fieldType == 'date':
                    if queryFields:
                        queryFields = f'{queryFields}, date_format(' \
                            f'{field.name()}, "%Y-%m-%d") {field.name()}'
                    else:
                        queryFields = 'date_format(' \
                            f'{field.name()}, "%Y-%m-%d") {field.name()}'
                elif fieldType == 'time':
                    if queryFields:
                        queryFields = f'{queryFields}, date_format(' \
                            f'{field.name()}, "%H:%i:%s.%f") {field.name()}'
                    else:
                        queryFields = 'date_format(' \
                            f'{field.name()}, %H:%i:%s.%f") {field.name()}'
                elif isNumber:
                    if queryFields:
                        queryFields = f'{queryFields}, ' \
                            f'format({field.name()}, ' \
                            f'{field.precision()}) {field.name()}'
                    else:
                        queryFields = f'format({field.name()}, ' \
                            f'{field.precision()}) {field.name()}'
                else:
                    if queryFields:
                        queryFields = f'{queryFields}, {field.name()}'
                    else:
                        queryFields = field.name()
        return queryFields
    # /queryFieldList

    def findPrimaryKey(fields, pks=None):
        """Take a best stab at which field is the feature ID or primary key
        without looking up the database server dictionary schema.
        Composite primary keys not supported
        :param fields: List of attribute fields for layer.
        :type fields: QgsFields
        :param pks: List of primary key field indexes (uses only first value).
        :type pks: int

        :returns: Name of field assumed to be the feature ID or primary key.
        :rtype: str
        """
        if pks:
            return fields.field(pks[0]).name()
        i = fields.lookupField('OGR_FID')
        if i < 0:
            i = fields.lookupField('ctid')
        if i < 0:
            i = fields.lookupField('oid')
        if i < 0:
            i = fields.lookupField('id')
        if i >= 0:
            return fields.at(i).name()
        """
                pk = Utilities.findFirst(
                    fields,
                    lambda field: field.typeName().lower().startswith('int'))
                if not pk:
                    pk = Utilities.findFirst(
                        fields,
                        lambda field: field.name().lower().endswith('id')
                    )
                if not pk:
                    pk = Utilities.findFirst(
                        fields,
                        lambda field: field.name().lower().endswith('index')
                    )
                if not pk:
                    pk = Utilities.findFirst(
                        fields,
                        lambda field: field.name().lower().endswith('no')
                    )
                if not pk:
                    pk = Utilities.findFirst(
                        fields,
                        lambda field: field.name().lower().endswith('num')
                    )
                if not pk:
                    pk = Utilities.findFirst(
                        fields,
                        lambda field: field.name().lower().endswith('code')
                    )
        """
        pk = fields[0]
        if pk:
            primaryKey = pk.name()
            if primaryKey.lower().endswith('id') or \
               primaryKey.lower().endswith('index') or \
               primaryKey.lower().endswith('no') or \
               primaryKey.lower().endswith('num') or \
               primaryKey.lower().endswith('code'):
                return primaryKey
            if pk.typeName().lower().startswith('int'):
                return primaryKey
        return None
    # /findPrimaryKey

    def querySelectionFeatureIDs(selection):
        """Get list of features IDs from a layer selection.
        :param selection: List of selected features from a layer.
        :type selection: QgsFeatureList

        :returns: List of selected feature IDs.
        :rtype: str[]
        """
        queryKeys = []
        for feature in selection:
            id = feature.id()
            queryKeys.append(id)
        return queryKeys
    # /querySelectionFeatureIDs

    def queryKeysList(selection, keyName1, keyName2=None):
        """Get list of key values from a layer selection for a SQL where clause.
        :param selection: List of selected features from a layer.
        :type selection: QgsFeatureList

        :param keyName1: Name of attribute key field from a layer.
        :type keyName1: str

        :param keyName2: Name of second attribute key field from a layer
                         for a composite key.
        :type keyName2: str

        :returns: list of key values.
        :rtype: str[]
        """
        queryKeys = []
        for feature in selection:
            id1 = feature[keyName1]
            if keyName2 is None:
                queryKeys.append(id1)
            else:
                id2 = feature[keyName2]
                queryKeys.append(tuple([id1, id2]))
        return queryKeys
    # /queryKeysList

    def queryKeysOrList(selection, keyName1, fieldType1, refField1,
                        keyName2=None, fieldType2=None, refField2=None):
        """Get list of key values from a layer selection for a layer filter.
        :param selection: List of selected features from a layer.
        :type selection: QgsFeatureList

        :param keyName1: Name of attribute key field from a layer.
        :type keyName1: str

        :param fieldType1: Key field type name (integer and string supported).
        :type fieldType1: str

        :param refField1: Name of key field from a referenced layer.
        :type refField1: str

        :param keyName2: Name of composite attribute key field from a layer.
        :type keyName2: str

        :param fieldType2: Composite key field type name
         (integer and string supported).
        :type fieldType2: str

        :param refField2: Name of composite key field from a referenced layer.
        :type refField2: str

        :returns: List of "OR" <key name> = <key values>
        :rtype: str
        """
        queryKeys = None
        for feature in selection:
            id1 = feature[keyName1]
            if keyName2 is None:
                if fieldType1 == 'string':
                    query = f"{refField1}='{id1}'"
                else:
                    query = f"{refField1}={id1}"
                if not queryKeys:
                    queryKeys = query
                elif Utilities.isDistinctKey(queryKeys, query):
                    queryKeys += f" OR {query}"
            else:
                id2 = feature[keyName2]
                if fieldType1 == 'string':
                    query = f"({refField1}='{id1}'"
                else:
                    query = f"({refField1}={id1}"
                if fieldType2 == 'string':
                    query += f" AND {refField2}='{id2}')"
                else:
                    query += f" AND {refField2}={id2})"
                if not queryKeys:
                    queryKeys = query
                elif Utilities.isDistinctKey(queryKeys, query):
                    queryKeys += f" OR {query}"
        return queryKeys
    # /queryKeysOrList

    def isDistinctKey(query, condition):
        """Test if a condition is already found in a query.
        :param query: Query condition made up of multiple 'OR' conditions.
        :type query: str

        :param condition: Query condition to test for.
        :type condition: str

        :returns: True if query condition is not found in query.
        :rtype: Boolean
        """
        # print(f'isDistinctKey {query}: {condition}')
        if not query or not condition:
            return False
        keys = " OR " + query + " "
        i = keys.find(" OR " + condition + " ")
        if i < 0:
            return True
        return False
    # /isDistinctKey

    def isFeatureSelected(layer, id):
        """Test if a given feature ID is already selected.
        :param layer: Vector layer of feature.
        :type layer: QgsVectorLayer

        :param id: Feature ID.
        :type id: int

        :returns: True if feature with given ID is selected.
                  False if not selected or not found.
        :rtype: Boolean
        """
        if not layer or not id:
            return False
        selection = layer.selectedFeatures()
        fid = Utilities.findFirst(
            selection,
            lambda feature: feature.id() == id)
        if fid == id:
            return True
        """
        for feature in selection:
            fid = feature.id()
            if fid == id:
                return True
        """
        return False
    # /isFeatureSelected

    def convertFieldType(value, type):
        """Convert from database field type.
        :param value: Field value.
        :type value: object

        :param type: Field type.
        :type type: str

        :returns: Value converted to python type.
        :rtype: object
        """
        if not value:
            return
        if type.lower().startswith('int'):
            newValue = int(value)
        elif type.lower().startswith('dec'):
            newValue = float(value)
        elif type.lower().startswith('real'):
            newValue = float(value)
        elif type.lower().startswith('float'):
            newValue = float(value)
        else:
            newValue = value
        return newValue
    # /convertFieldType

    def readDatabaseByKeys(parent, sourceConfig, fields,
                           querySchema, queryTable,
                           queryKeyField1, queryKeyField2, queryKeys,
                           mineData):
        """Read data from database server.
        Selects rows where the key field matches any of the given key values.
        Builds secure query to execute on  database.
        :param parent: Parent application window or dialog.
        :type parent: QtWidget

        :param sourceConfig: Database connection components.
        :type sourceConfig: SourceConfig

        :param fields: List of attribute fields for layer.
        :type fields: QgsFields

        :param querySchema: Schema name for SQL query statement.
        :type sql: str

        :param queryTable: Table name for SQL query statement.
        :type sql: str

        :param queryKeyField1: Key field name for SQL query statement.
        :type sql: str

        :param queryKeyField2: Composite key field name for SQL query statement.
        :type sql: str

        :param queryKeys: Key field values for SQL query statement.
        :type sql: str[]

        :param mineData: Vector layer data provider.
        :type mineData: QgsVectorDataProvider

        :returns: Vector layer data provider.
        :rtype: QgsVectorDataProvider
        """
        if mineData:
            mineData.truncate()
        if queryTable is None or \
           queryKeyField1 is None or queryKeys is None:
            return mineData
        storageType = sourceConfig.get("databasetype")
        dbURL = Utilities.getConnectionURL(parent, storageType, sourceConfig)
        if dbURL is None:
            return mineData
        engine = create_engine(dbURL)
        session = Session(engine)
        metadata = MetaData()

        (columns, classColumns) = Utilities.queryColumns(fields)
        TableClass = type("TableClass", (Table,), classColumns)

        alchemyTable = TableClass(queryTable, metadata, schema=querySchema)
        for column in columns:
            alchemyTable.append_column(column)
        keyColumn1 = alchemyTable.columns.get(queryKeyField1)
        if queryKeyField2 is None:
            stmt = select(alchemyTable).where(keyColumn1.in_(queryKeys))
        else:
            keyColumn2 = alchemyTable.columns.get(queryKeyField2)
            """
            # SQLAlchemy statement that works for most databases,
            #  but not SQL Server
            stmt = \
                select(alchemyTable) \
                .where(tuple_(keyColumn1, keyColumn2).in_(queryKeys))
            """
            stmt = \
                select(alchemyTable) \
                .where(or_(
                    *[
                        and_(keyColumn1 == a, keyColumn2 == b)
                        for a, b in queryKeys
                    ]
                ))
        # print(stmt)  # debug
        queryData = session.execute(stmt)
        for row in queryData:
            # print(f'row={row}')
            mineFeature = QgsFeature(fields)
            i = 0
            for f in row:
                field = fields.field(i)
                fieldType = Utilities.lowerCase(field.typeName())
                if fieldType == "datetime" or fieldType == "date" \
                   or fieldType == "time":
                    if f is None:
                        d = None
                    else:
                        d = f.isoformat()
                else:
                    d = f
                mineFeature.setAttribute(i, d)
                i += 1
            mineData.addFeatures([mineFeature])

        return mineData
    # /readDatabaseByKeys

    def readDatabaseByConditions(parent, sourceConfig, fields,
                                 querySchema, queryTable, queryConditions,
                                 mineData):
        """Read data from database server.
        Selects rows where the list of conditions match.
        Builds secure query to execute on  database.
        :param parent: Parent application window or dialog.
        :type parent: QtWidget

        :param sourceConfig: Database connection components.
        :type sourceConfig: SourceConfig

        :param fields: List of attribute fields for layer.
        :type fields: QgsFields

        :param querySchema: Schema name for SQL query statement.
        :type sql: str

        :param queryTable: Table name for SQL query statement.
        :type sql: str

        :param queryKeyField: Key field names for SQL query statement.
        :type sql: str

        :param queryKeys: Key field values for SQL query statement.
        :type sql: str[]

        :param mineData: Vector layer data provider.
        :type mineData: QgsVectorDataProvider

        :returns: Vector layer data provider.
        :rtype: QgsVectorDataProvider
        """
        if mineData:
            mineData.truncate()
        if queryTable is None or queryConditions is None:
            return mineData
        storageType = sourceConfig.get("databasetype")
        dbURL = Utilities.getConnectionURL(parent, storageType, sourceConfig)
        if dbURL is None:
            return mineData
        engine = create_engine(dbURL)
        session = Session(engine)
        metadata = MetaData()

        (columns, classColumns) = Utilities.queryColumns(fields)
        TableClass = type("TableClass", (Table,), classColumns)

        alchemyTable = TableClass(queryTable, metadata, schema=querySchema)
        for column in columns:
            alchemyTable.append_column(column)
        stmt = select(alchemyTable)
        for condition in queryConditions:
            # print(f"{condition}")
            con = condition.split()
            if len(con) > 2:
                field = con[0]
                op = con[1]
                val = ' '.join(con[2:])
            keyColumn = alchemyTable.columns.get(field)
            match op.upper():
                case "=" | "==":
                    stmt = stmt.where(keyColumn.__eq__(
                        Utilities.stripDelimiters(val)))
                case "!=" | "<>":
                    stmt = stmt.where(keyColumn.__ne__(
                        Utilities.stripDelimiters(val)))
                case "<":
                    stmt = stmt.where(keyColumn.__lt__(
                        Utilities.stripDelimiters(val)))
                case "<=":
                    stmt = stmt.where(keyColumn.__le__(
                        Utilities.stripDelimiters(val)))
                case ">":
                    stmt = stmt.where(keyColumn.__gt__(
                        Utilities.stripDelimiters(val)))
                case ">=":
                    stmt = stmt.where(keyColumn.__ge__(
                        Utilities.stripDelimiters(val)))
                case "BETWEEN":
                    if "__AND__" in val:
                        p1 = val[0:val.index("__AND__") - 1]
                        p1 = Utilities.stripDelimiters(p1)
                        p2 = val[val.index("__AND__") + 8:]
                        p2 = Utilities.stripDelimiters(p2)
                        stmt = stmt.where(keyColumn.between(p1, p2))
                    else:
                        stmt = stmt.where(keyColumn.__ge__(
                            Utilities.stripDelimiters(val)))
                case "IN":
                    queryKeys = val.lstrip("()").rstrip(")").split(",")
                    for i, item in enumerate(queryKeys):
                        queryKeys[i] = Utilities.stripDelimiters(
                            queryKeys[i].strip())
                    stmt = stmt.where(keyColumn.in_(queryKeys))
                case "NOTIN":
                    queryKeys = val.lstrip("()").rstrip(")").split(",")
                    for i, item in enumerate(queryKeys):
                        queryKeys[i] = Utilities.stripDelimiters(
                            queryKeys[i].strip())
                    stmt = stmt.where(keyColumn.not_in(queryKeys))
                case "IS":
                    if val == "NULL":
                        stmt = stmt.where(keyColumn.is_(None))
                    else:
                        stmt = stmt.where(keyColumn.is_(
                            Utilities.stripDelimiters(val)))
                case "ISNOT":
                    if val == "NULL":
                        stmt = stmt.where(keyColumn.is_not(None))
                    else:
                        stmt = stmt.where(keyColumn.is_not(
                            Utilities.stripDelimiters(val)))
                case "LIKE":
                    stmt = stmt.where(keyColumn.like(
                        Utilities.stripDelimiters(val)))
                case "ILIKE":
                    stmt = stmt.where(keyColumn.ilike(
                        Utilities.stripDelimiters(val)))
                case "STARTSWITH":
                    stmt = stmt.where(keyColumn.startswith(
                        Utilities.stripDelimiters(val)))
                case "ENDSWITH":
                    stmt = stmt.where(keyColumn.endswith(
                        Utilities.stripDelimiters(val)))
                case "CONTAINS":
                    stmt = stmt.where(keyColumn.contains(
                        Utilities.stripDelimiters(val)))
                case _:
                    stmt = stmt.where(keyColumn.__eq__(
                        Utilities.stripDelimiters(val)))
        # print(stmt)
        queryData = session.execute(stmt)
        for row in queryData:
            # print(f'row={row}')
            mineFeature = QgsFeature(fields)
            i = 0
            for f in row:
                field = fields.field(i)
                fieldType = Utilities.lowerCase(field.typeName())
                if fieldType == "datetime" or fieldType == "date" \
                   or fieldType == "time":
                    if f is None:
                        d = None
                    else:
                        d = f.isoformat()
                else:
                    d = f
                mineFeature.setAttribute(i, d)
                i += 1
            mineData.addFeatures([mineFeature])

        return mineData
    # /readDatabaseByConditions

    def getConnectionURL(parent, storageType, sourceConfig):
        """Get SQLAlchemy connection string for database server.
        :param parent: Parent application window or dialog.
        :type parent: QtWidget

        :param storageType: Database type name.
        :type storageType: Str

        :param sourceConfig: Database connection components.
        :type sourceConfig: SourceConfig

        :returns: SQLAlchemy database connection URL.
        :rtype: Str
        """
        if not HAS_ALCHEMY:
            msg = MessageBoxes.translate(
                "Python module 'sqlalchemy' not found.\n"
                f"Install python-sqlalchemy for Python v.{sys.version}\n"
                "from your operating system distribution.")
            MessageBoxes.messageBox(
                parent,
                MessageBoxes.WARNING,
                APP_NAME,
                f'{msg}')
            return None
        isMysql = storageType.lower() == "mysql" \
            or storageType.lower() == "mariadb"
        isMssql = storageType.lower() == "mssql"
        isSqlite = storageType.lower() == "sqlite" \
            or storageType.lower() == "gpkg"
        isOracle = storageType.lower() == "oracle"
        isPostgres = storageType.lower() == "postgres" \
            or storageType.lower() == "redshift"
        isODBC = storageType.lower() == "odbc"
        if isMysql:
            if HAS_MARIADB:
                dbURL = \
                    f"mariadb+mariadbconnector:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f':{int(sourceConfig.get("port"))}' \
                    f"/{sourceConfig.get("databasename")}"
            elif HAS_MYSQL:
                dbURL = \
                    f"mysql+mysqlconnector:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f':{int(sourceConfig.get("port"))}' \
                    f"/{sourceConfig.get("databasename")}"
            elif HAS_PYMYSQL:
                dbURL = \
                    f"mysql+pymysql:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f':{int(sourceConfig.get("port"))}' \
                    f"/{sourceConfig.get("databasename")}"
            else:
                MessageBoxes.messageBox(
                    parent,
                    MessageBoxes.WARNING,
                    APP_NAME,
                    MessageBoxes.translate(
                        "No Python module for MySQL/MariaDB Connector found.\n"
                        "Install Python MySQL/MariaDB connector module."))
                return None
        elif isSqlite:
            if HAS_SQLITE:
                dbURL = \
                    f"sqlite+pysqlite:" \
                    f"///{sourceConfig.get("path")}"
            else:
                MessageBoxes.messageBox(
                    parent,
                    MessageBoxes.WARNING,
                    APP_NAME,
                    MessageBoxes.translate(
                        "No Python module for SQLite found.\n"
                        "Install Python sqlite3 module."))
                return None
        elif isMssql:
            if HAS_MSSQL:
                dbURL = \
                    f"mssql+pymssql:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f':{int(sourceConfig.get("port"))}' \
                    f"/{sourceConfig.get("databasename")}"
            else:
                MessageBoxes.messageBox(
                    parent,
                    MessageBoxes.WARNING,
                    APP_NAME,
                    MessageBoxes.translate(
                        "No Python module for Microsoft SQL Server Connector "
                        "found.\n"
                        "Install Python pymssql module."))
                return None
        elif isOracle:
            if HAS_ORACLE:
                dbURL = \
                    f"oracle+cx_oracle:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f':{int(sourceConfig.get("port"))}' \
                    f"/{sourceConfig.get("databasename")}"
            else:
                MessageBoxes.messageBox(
                    parent,
                    MessageBoxes.WARNING,
                    APP_NAME,
                    MessageBoxes.translate(
                        "No Python module for Oracle Connector found.\n"
                        "Install Python cx_Oracle module."))
                return None
        elif isPostgres:
            if HAS_PG2 or HAS_PG3:
                dbURL = \
                    f"postgresql+psycopg:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f"/{sourceConfig.get("databasename")}"
            else:
                msg = MessageBoxes.translate(
                    "No Python module for Postgres Connector found.\n"
                    "Install Python psycopg2 or psycopg3 module.")
                MessageBoxes.messageBox(
                    parent,
                    MessageBoxes.WARNING,
                    APP_NAME,
                    msg)
                return None
        elif isODBC:
            if HAS_ODBC:
                dbURL = \
                    f"mssql+pyodbc:" \
                    f"//{sourceConfig.get("username")}" \
                    f":{sourceConfig.get("password")}" \
                    f"@{sourceConfig.get("hostname")}" \
                    f':{int(sourceConfig.get("port"))}' \
                    f"/{sourceConfig.get("databasename")}"
            else:
                MessageBoxes.messageBox(
                    parent,
                    MessageBoxes.WARNING,
                    APP_NAME,
                    MessageBoxes.translate(
                        "No Python module for ODBC Connector found.\n"
                        "Install Python pyodbc module."))
                return None
        else:
            msg = MessageBoxes.translate("Database source type unsupported:")
            MessageBoxes.messageBox(
                parent,
                MessageBoxes.INFORMATION,
                APP_NAME,
                f'{msg} {storageType}')
            return None
        return dbURL
    # /getConnectionURL

    def queryColumns(fields):
        """Get list of table fields for SQL SELECT statement
        :param fields: List of attribute fields for layer.
        :type fields: QgsFields

        :returns: list and dictionary of field definitions.
        :rtype: (str[], str{})
        """
        columns = []
        dict = {}
        for field in fields:
            name = field.name()
            indx = fields.indexOf(name)
            if fields.fieldOrigin(indx) == fields.OriginProvider:
                # print(f'Field: {field}\t{field.typeName()}')
                fieldType = Utilities.lowerCase(field.typeName())
                if fieldType == 'datetime' or fieldType == 'timestamp':
                    columns.append(Column(name, DateTime()))
                    dict[name] = DateTime()
                elif fieldType == 'date':
                    columns.append(Column(name, Date()))
                    dict[name] = Date()
                elif fieldType == 'time':
                    columns.append(Column(name, Time()))
                    dict[name] = Time()
                elif fieldType.startswith('real'):
                    columns.append(Column(name, Integer()))
                    dict[name] = Integer()
                elif fieldType.startswith('integer'):
                    columns.append(Column(name, Integer()))
                    dict[name] = Integer()
                elif fieldType.startswith('double'):
                    columns.append(Column(name, Double()))
                    dict[name] = Double()
                elif fieldType.startswith('float'):
                    columns.append(Column(name, Float()))
                    dict[name] = Float()
                else:
                    columns.append(Column(name, String()))
                    dict[name] = String()
                    # field.length()
        return (columns, dict)
    # /queryColumns
