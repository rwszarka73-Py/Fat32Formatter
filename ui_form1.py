# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'form1.ui'
##
## Created by: Qt User Interface Compiler version 6.12.0
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QLabel,
    QLineEdit, QMainWindow, QProgressBar, QPushButton,
    QSizePolicy, QWidget)

class Ui_Form1(object):
    def setupUi(self, Form1):
        if not Form1.objectName():
            Form1.setObjectName(u"Form1")
        Form1.resize(560, 672)
        icon = QIcon()
        icon.addFile(u"icon.svg", QSize(), QIcon.Mode.Normal, QIcon.State.Off)
        Form1.setWindowIcon(icon)
        self.centralwidget = QWidget(Form1)
        self.centralwidget.setObjectName(u"centralwidget")
        self.lblHeader = QLabel(self.centralwidget)
        self.lblHeader.setObjectName(u"lblHeader")
        self.lblHeader.setGeometry(QRect(0, 0, 560, 124))
        self.lblCardDrive = QLabel(self.centralwidget)
        self.lblCardDrive.setObjectName(u"lblCardDrive")
        self.lblCardDrive.setGeometry(QRect(20, 144, 520, 172))
        self.lblCardOptions = QLabel(self.centralwidget)
        self.lblCardOptions.setObjectName(u"lblCardOptions")
        self.lblCardOptions.setGeometry(QRect(20, 332, 520, 146))
        self.lblIcon = QLabel(self.centralwidget)
        self.lblIcon.setObjectName(u"lblIcon")
        self.lblIcon.setGeometry(QRect(28, 32, 60, 60))
        self.lblTitle = QLabel(self.centralwidget)
        self.lblTitle.setObjectName(u"lblTitle")
        self.lblTitle.setGeometry(QRect(104, 30, 420, 36))
        self.lblSubtitle = QLabel(self.centralwidget)
        self.lblSubtitle.setObjectName(u"lblSubtitle")
        self.lblSubtitle.setGeometry(QRect(104, 68, 430, 24))
        self.lblDriveCaption = QLabel(self.centralwidget)
        self.lblDriveCaption.setObjectName(u"lblDriveCaption")
        self.lblDriveCaption.setGeometry(QRect(40, 160, 200, 20))
        self.chkShowAll = QCheckBox(self.centralwidget)
        self.chkShowAll.setObjectName(u"chkShowAll")
        self.chkShowAll.setGeometry(QRect(360, 158, 160, 24))
        self.cboDrive = QComboBox(self.centralwidget)
        self.cboDrive.setObjectName(u"cboDrive")
        self.cboDrive.setGeometry(QRect(40, 186, 420, 42))
        self.btnRefresh = QPushButton(self.centralwidget)
        self.btnRefresh.setObjectName(u"btnRefresh")
        self.btnRefresh.setGeometry(QRect(470, 186, 50, 42))
        self.lblDetails = QLabel(self.centralwidget)
        self.lblDetails.setObjectName(u"lblDetails")
        self.lblDetails.setGeometry(QRect(40, 236, 480, 64))
        self.lblDetails.setWordWrap(True)
        self.lblLabelCaption = QLabel(self.centralwidget)
        self.lblLabelCaption.setObjectName(u"lblLabelCaption")
        self.lblLabelCaption.setGeometry(QRect(40, 348, 230, 20))
        self.txtLabel = QLineEdit(self.centralwidget)
        self.txtLabel.setObjectName(u"txtLabel")
        self.txtLabel.setGeometry(QRect(40, 372, 230, 42))
        self.txtLabel.setMaxLength(11)
        self.lblClusterCaption = QLabel(self.centralwidget)
        self.lblClusterCaption.setObjectName(u"lblClusterCaption")
        self.lblClusterCaption.setGeometry(QRect(290, 348, 230, 20))
        self.cboCluster = QComboBox(self.centralwidget)
        self.cboCluster.setObjectName(u"cboCluster")
        self.cboCluster.setGeometry(QRect(290, 372, 230, 42))
        self.chkCheck = QCheckBox(self.centralwidget)
        self.chkCheck.setObjectName(u"chkCheck")
        self.chkCheck.setGeometry(QRect(40, 430, 480, 26))
        self.lblWarning = QLabel(self.centralwidget)
        self.lblWarning.setObjectName(u"lblWarning")
        self.lblWarning.setGeometry(QRect(20, 494, 520, 42))
        self.lblWarning.setWordWrap(True)
        self.progressBar = QProgressBar(self.centralwidget)
        self.progressBar.setObjectName(u"progressBar")
        self.progressBar.setGeometry(QRect(20, 552, 520, 8))
        self.progressBar.setMinimum(0)
        self.progressBar.setMaximum(100)
        self.progressBar.setValue(0)
        self.progressBar.setTextVisible(False)
        self.lblStatus = QLabel(self.centralwidget)
        self.lblStatus.setObjectName(u"lblStatus")
        self.lblStatus.setGeometry(QRect(20, 566, 520, 22))
        self.btnFormat = QPushButton(self.centralwidget)
        self.btnFormat.setObjectName(u"btnFormat")
        self.btnFormat.setGeometry(QRect(20, 598, 520, 54))
        Form1.setCentralWidget(self.centralwidget)

        self.retranslateUi(Form1)

        QMetaObject.connectSlotsByName(Form1)
    # setupUi

    def retranslateUi(self, Form1):
        Form1.setWindowTitle(QCoreApplication.translate("Form1", u"FAT32 Formatter", None))
        self.centralwidget.setProperty(u"designSize", QCoreApplication.translate("Form1", u"560,672", None))
        self.lblHeader.setText("")
        self.lblCardDrive.setText("")
        self.lblCardOptions.setText("")
        self.lblIcon.setText("")
        self.lblTitle.setText(QCoreApplication.translate("Form1", u"FAT32 Formatter", None))
        self.lblSubtitle.setText(QCoreApplication.translate("Form1", u"Format any USB drive or SD card as FAT32 \u2014 even over 32 GB.", None))
        self.lblDriveCaption.setText(QCoreApplication.translate("Form1", u"DRIVE", None))
        self.chkShowAll.setText(QCoreApplication.translate("Form1", u"Show all drives", None))
#if QT_CONFIG(tooltip)
        self.btnRefresh.setToolTip(QCoreApplication.translate("Form1", u"Refresh the drive list", None))
#endif // QT_CONFIG(tooltip)
        self.btnRefresh.setText(QCoreApplication.translate("Form1", u"\u27f3", None))
        self.lblDetails.setText("")
        self.lblLabelCaption.setText(QCoreApplication.translate("Form1", u"VOLUME LABEL", None))
        self.txtLabel.setText(QCoreApplication.translate("Form1", u"USB", None))
        self.txtLabel.setPlaceholderText(QCoreApplication.translate("Form1", u"NO NAME", None))
        self.lblClusterCaption.setText(QCoreApplication.translate("Form1", u"CLUSTER SIZE", None))
        self.chkCheck.setText(QCoreApplication.translate("Form1", u"Check the drive for bad blocks (much slower)", None))
        self.lblWarning.setText(QCoreApplication.translate("Form1", u"\u26a0  Everything on the selected drive will be erased.", None))
        self.lblStatus.setText(QCoreApplication.translate("Form1", u"Ready", None))
        self.btnFormat.setText(QCoreApplication.translate("Form1", u"Format as FAT32", None))
    # retranslateUi

