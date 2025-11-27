import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                            QPushButton, QFileDialog, QLabel, QMessageBox, QStatusBar,
                            QFrame, QMenu, QAction, QInputDialog, QDialog, QFormLayout, QSpinBox,
                            QDoubleSpinBox, QComboBox, QCheckBox)
from PyQt5.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QFont, QCursor
from PyQt5.QtCore import Qt, QRect, QPoint, QSize

class ImageViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        # 初始化变量
        self.image = None
        self.original_image = None
        self.pixmap = None
        self.scaled_pixmap = None
        self.scale = 1.0
        self.last_pos = QPoint()
        self.dragging = False
        self.pan_offset = QPoint()
        self.zoom_factor = 1.1
        self.crop_rect = None
        self.is_cropping = False
        self.start_crop_pos = QPoint()
        self.current_pixel_info = ""
        self.file_path = ""
        self.show_grid = False
        self.grid_size = 10
        self.rotation = 0  # 旋转角度（0, 90, 180, 270）
        self.brightness = 100  # 亮度（0-200，100为原始）
        self.contrast = 100  # 对比度（0-200，100为原始）
        
    def initUI(self):
        # 设置窗口
        self.setWindowTitle('高级图片查看器')
        self.setGeometry(100, 100, 1000, 800)
        
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建工具栏布局
        toolbar_layout = QHBoxLayout()
        
        # 创建按钮
        self.open_button = QPushButton('打开图片')
        self.save_button = QPushButton('保存图片')
        self.save_as_button = QPushButton('另存为')
        self.crop_button = QPushButton('裁切图片')
        self.reset_button = QPushButton('重置视图')
        self.grid_button = QPushButton('显示/隐藏网格')
        
        # 新增功能按钮
        self.rotate_left_button = QPushButton('向左旋转')
        self.rotate_right_button = QPushButton('向右旋转')
        self.flip_horizontal_button = QPushButton('水平翻转')
        self.flip_vertical_button = QPushButton('垂直翻转')
        self.zoom_fit_button = QPushButton('适应窗口')
        self.zoom_100_button = QPushButton('100%')
        self.custom_zoom_button = QPushButton('自定义缩放')
        
        # 添加按钮到工具栏
        toolbar_layout.addWidget(self.open_button)
        toolbar_layout.addWidget(self.save_button)
        toolbar_layout.addWidget(self.save_as_button)
        toolbar_layout.addWidget(self.crop_button)
        
        # 添加分隔符
        separator1 = QFrame()
        separator1.setFrameShape(QFrame.VLine)
        separator1.setFrameShadow(QFrame.Sunken)
        toolbar_layout.addWidget(separator1)
        
        toolbar_layout.addWidget(self.rotate_left_button)
        toolbar_layout.addWidget(self.rotate_right_button)
        toolbar_layout.addWidget(self.flip_horizontal_button)
        toolbar_layout.addWidget(self.flip_vertical_button)
        
        # 添加分隔符
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.VLine)
        separator2.setFrameShadow(QFrame.Sunken)
        toolbar_layout.addWidget(separator2)
        
        toolbar_layout.addWidget(self.reset_button)
        toolbar_layout.addWidget(self.zoom_fit_button)
        toolbar_layout.addWidget(self.zoom_100_button)
        toolbar_layout.addWidget(self.custom_zoom_button)
        toolbar_layout.addWidget(self.grid_button)
        toolbar_layout.addStretch()
        
        # 创建图片标签
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMouseTracking(True)
        self.image_label.setMinimumSize(100, 100)
        
        # 像素信息标签
        self.pixel_label = QLabel("坐标: --, 颜色: #----")
        self.pixel_label.setFixedHeight(20)
        
        # 添加到主布局
        main_layout.addLayout(toolbar_layout)
        main_layout.addWidget(self.image_label)
        main_layout.addWidget(self.pixel_label)
        
        # 创建状态栏
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        
        # 连接信号和槽
        self.open_button.clicked.connect(self.open_image)
        self.save_button.clicked.connect(self.save_image)
        self.save_as_button.clicked.connect(self.save_image_as)
        self.crop_button.clicked.connect(self.toggle_cropping)
        self.reset_button.clicked.connect(self.reset_view)
        self.grid_button.clicked.connect(self.toggle_grid)
        
        # 连接新增功能按钮
        self.rotate_left_button.clicked.connect(lambda: self.rotate_image(-90))
        self.rotate_right_button.clicked.connect(lambda: self.rotate_image(90))
        self.flip_horizontal_button.clicked.connect(lambda: self.flip_image(True))
        self.flip_vertical_button.clicked.connect(lambda: self.flip_image(False))
        self.zoom_fit_button.clicked.connect(self.zoom_to_fit)
        self.zoom_100_button.clicked.connect(self.zoom_to_100)
        self.custom_zoom_button.clicked.connect(self.custom_zoom)
        
        # 鼠标事件
        self.image_label.mousePressEvent = self.mouse_press_event
        self.image_label.mouseMoveEvent = self.mouse_move_event
        self.image_label.mouseReleaseEvent = self.mouse_release_event
        self.image_label.wheelEvent = self.wheel_event
        
        # 键盘事件
        self.image_label.setFocusPolicy(Qt.StrongFocus)
        self.image_label.keyPressEvent = self.key_press_event
        
        # 禁用初始状态下的按钮
        self.save_button.setEnabled(False)
        self.save_as_button.setEnabled(False)
        self.crop_button.setEnabled(False)
        self.reset_button.setEnabled(False)
        self.grid_button.setEnabled(False)
        self.rotate_left_button.setEnabled(False)
        self.rotate_right_button.setEnabled(False)
        self.flip_horizontal_button.setEnabled(False)
        self.flip_vertical_button.setEnabled(False)
        self.zoom_fit_button.setEnabled(False)
        self.zoom_100_button.setEnabled(False)
        self.custom_zoom_button.setEnabled(False)
        
        # 添加右键菜单
        self.image_label.setContextMenuPolicy(Qt.CustomContextMenu)
        self.image_label.customContextMenuRequested.connect(self.show_context_menu)
        
    def show_context_menu(self, position):
        context_menu = QMenu()
        
        zoom_in_action = QAction("放大", self)
        zoom_out_action = QAction("缩小", self)
        zoom_fit_action = QAction("适应窗口", self)
        zoom_100_action = QAction("100%", self)
        custom_zoom_action = QAction("自定义缩放", self)
        reset_view_action = QAction("重置视图", self)
        save_action = QAction("保存", self)
        save_as_action = QAction("另存为", self)
        crop_action = QAction("裁切", self)
        rotate_left_action = QAction("向左旋转", self)
        rotate_right_action = QAction("向右旋转", self)
        flip_horizontal_action = QAction("水平翻转", self)
        flip_vertical_action = QAction("垂直翻转", self)
        grid_action = QAction("显示/隐藏网格", self)
        properties_action = QAction("图片属性", self)
        
        zoom_in_action.triggered.connect(lambda: self.zoom_image(1.1))
        zoom_out_action.triggered.connect(lambda: self.zoom_image(0.9))
        zoom_fit_action.triggered.connect(self.zoom_to_fit)
        zoom_100_action.triggered.connect(self.zoom_to_100)
        custom_zoom_action.triggered.connect(self.custom_zoom)
        reset_view_action.triggered.connect(self.reset_view)
        save_action.triggered.connect(self.save_image)
        save_as_action.triggered.connect(self.save_image_as)
        crop_action.triggered.connect(self.toggle_cropping)
        rotate_left_action.triggered.connect(lambda: self.rotate_image(-90))
        rotate_right_action.triggered.connect(lambda: self.rotate_image(90))
        flip_horizontal_action.triggered.connect(lambda: self.flip_image(True))
        flip_vertical_action.triggered.connect(lambda: self.flip_image(False))
        grid_action.triggered.connect(self.toggle_grid)
        properties_action.triggered.connect(self.show_image_properties)
        
        # 根据当前状态启用或禁用菜单项
        save_action.setEnabled(bool(self.image))
        save_as_action.setEnabled(bool(self.image))
        crop_action.setEnabled(bool(self.image))
        grid_action.setEnabled(bool(self.image))
        properties_action.setEnabled(bool(self.image))
        
        context_menu.addAction(zoom_in_action)
        context_menu.addAction(zoom_out_action)
        context_menu.addAction(zoom_fit_action)
        context_menu.addAction(zoom_100_action)
        context_menu.addAction(custom_zoom_action)
        context_menu.addSeparator()
        context_menu.addAction(reset_view_action)
        context_menu.addSeparator()
        context_menu.addAction(rotate_left_action)
        context_menu.addAction(rotate_right_action)
        context_menu.addAction(flip_horizontal_action)
        context_menu.addAction(flip_vertical_action)
        context_menu.addSeparator()
        context_menu.addAction(save_action)
        context_menu.addAction(save_as_action)
        context_menu.addSeparator()
        context_menu.addAction(crop_action)
        context_menu.addAction(grid_action)
        context_menu.addSeparator()
        context_menu.addAction(properties_action)
        
        context_menu.exec_(self.image_label.mapToGlobal(position))
    
    def open_image(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开图片", "", 
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif *.tiff *.webp *.svg);;所有文件 (*)", 
            options=options
        )
        
        if file_path:
            try:
                self.file_path = file_path
                # 直接从文件加载图片，QImage会自动处理格式，确保原始质量
                self.original_image = QImage(file_path)
                self.image = QImage(file_path)
                if self.image.isNull():
                    QMessageBox.warning(self, "错误", "无法加载图片")
                    return
                
                # 重置参数
                self.rotation = 0
                self.brightness = 100
                self.contrast = 100
                
                # 重置视图参数
                self.reset_view()
                
                # 启用按钮
                self.save_button.setEnabled(True)
                self.save_as_button.setEnabled(True)
                self.crop_button.setEnabled(True)
                self.reset_button.setEnabled(True)
                self.grid_button.setEnabled(True)
                self.rotate_left_button.setEnabled(True)
                self.rotate_right_button.setEnabled(True)
                self.flip_horizontal_button.setEnabled(True)
                self.flip_vertical_button.setEnabled(True)
                self.zoom_fit_button.setEnabled(True)
                self.zoom_100_button.setEnabled(True)
                self.custom_zoom_button.setEnabled(True)
                
                # 更新状态栏
                self.statusBar.showMessage(f"已打开: {os.path.basename(file_path)}")
                
            except Exception as e:
                QMessageBox.warning(self, "错误", f"加载图片时出错: {str(e)}")
    
    def save_image(self):
        if self.image and self.file_path:
            try:
                if self.image.save(self.file_path):
                    self.statusBar.showMessage(f"已保存到: {os.path.basename(self.file_path)}")
                else:
                    QMessageBox.warning(self, "错误", "保存图片失败")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"保存图片时出错: {str(e)}")
    
    def save_image_as(self):
        if self.image:
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存图片", "", 
                "PNG图片 (*.png);;JPEG图片 (*.jpg *.jpeg);;BMP图片 (*.bmp);;TIFF图片 (*.tiff);;WebP图片 (*.webp);;所有文件 (*)",
                options=options
            )
            
            if file_path:
                try:
                    # 确保有文件扩展名
                    if not any(file_path.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp']):
                        file_path += '.png'
                    
                    if self.image.save(file_path):
                        self.file_path = file_path
                        self.statusBar.showMessage(f"已保存到: {os.path.basename(file_path)}")
                    else:
                        QMessageBox.warning(self, "错误", "保存图片失败")
                except Exception as e:
                    QMessageBox.warning(self, "错误", f"保存图片时出错: {str(e)}")
    
    def toggle_cropping(self):
        if self.image:
            self.is_cropping = not self.is_cropping
            if self.is_cropping:
                self.crop_button.setText('完成裁切')
                self.statusBar.showMessage("裁切模式: 拖动鼠标选择裁切区域")
                self.crop_rect = None
            else:
                self.crop_button.setText('裁切图片')
                if self.crop_rect and not self.crop_rect.isEmpty():
                    self.apply_crop()
                self.statusBar.showMessage("已退出裁切模式")
    
    def apply_crop(self):
        if self.image and self.crop_rect:
            # 计算实际的裁切区域（考虑缩放和偏移）
            scaled_rect = QRect(
                int((self.crop_rect.x() - self.pan_offset.x()) / self.scale),
                int((self.crop_rect.y() - self.pan_offset.y()) / self.scale),
                int(self.crop_rect.width() / self.scale),
                int(self.crop_rect.height() / self.scale)
            )
            
            # 确保裁切区域在图像范围内
            scaled_rect = scaled_rect.intersected(QRect(0, 0, self.image.width(), self.image.height()))
            
            if not scaled_rect.isEmpty():
                # 创建裁切后的临时图像
                cropped_image = self.image.copy(scaled_rect)
                
                # 询问用户是否保存裁切后的图片
                reply = QMessageBox.question(self, "保存裁切图片", 
                                           f"是否保存裁切后的图片？({scaled_rect.width()}x{scaled_rect.height()})",
                                           QMessageBox.Save | QMessageBox.Cancel, QMessageBox.Save)
                
                if reply == QMessageBox.Save:
                    # 弹出另存为对话框
                    options = QFileDialog.Options()
                    file_path, _ = QFileDialog.getSaveFileName(
                        self, "保存裁切图片", "", 
                        "PNG图片 (*.png);;JPEG图片 (*.jpg *.jpeg);;BMP图片 (*.bmp);;TIFF图片 (*.tiff);;WebP图片 (*.webp);;所有文件 (*)",
                        options=options
                    )
                    
                    if file_path:
                        try:
                            # 确保有文件扩展名
                            if not any(file_path.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp']):
                                file_path += '.png'
                            
                            if cropped_image.save(file_path):
                                # 更新当前图像为裁切后的图像
                                self.image = cropped_image
                                self.pixmap = QPixmap.fromImage(self.image)
                                self.file_path = file_path
                                self.reset_view()
                                self.statusBar.showMessage(f"已裁切并保存图片至 {file_path}")
                            else:
                                QMessageBox.warning(self, "错误", "保存图片失败")
                                # 保持原图像不变
                        except Exception as e:
                            QMessageBox.warning(self, "错误", f"保存图片时出错: {str(e)}")
                            # 保持原图像不变
                    else:
                        # 用户取消了保存，保持原图像不变
                        self.statusBar.showMessage("裁切已取消")
                else:
                    # 用户取消了保存，保持原图像不变
                    self.statusBar.showMessage("裁切已取消")
            self.crop_rect = None
    
    def reset_view(self):
        if self.image:
            self.pixmap = QPixmap.fromImage(self.image)
            self.pan_offset = QPoint()
            
            # 计算合适的初始缩放比例，确保图片不超过窗口大小且保持原比例
            label_width = self.image_label.width()
            label_height = self.image_label.height()
            
            # 计算宽高比例
            scale_x = label_width / self.image.width()
            scale_y = label_height / self.image.height()
            
            # 取较小的比例，确保图片完全显示在窗口内
            self.scale = min(scale_x, scale_y)
            
            # 限制最小缩放，避免图片过小
            if self.scale < 0.1:
                self.scale = 0.1
            
            self.update_display()
            self.statusBar.showMessage(f"图片: {self.image.width()}x{self.image.height()} 像素")
    
    def zoom_to_fit(self):
        """缩放图片以适应窗口大小"""
        if self.image:
            label_width = self.image_label.width()
            label_height = self.image_label.height()
            
            scale_x = label_width / self.image.width()
            scale_y = label_height / self.image.height()
            
            self.scale = min(scale_x, scale_y)
            if self.scale < 0.1:
                self.scale = 0.1
            
            self.pan_offset = QPoint()
            self.update_display()
            self.statusBar.showMessage(f"缩放: 适应窗口 ({self.scale:.1%})")
    
    def zoom_to_100(self):
        """缩放到100%比例"""
        if self.image:
            self.scale = 1.0
            self.pan_offset = QPoint()
            self.update_display()
            self.statusBar.showMessage("缩放: 100%")
    
    def custom_zoom(self):
        """自定义缩放比例"""
        if self.image:
            zoom_percent, ok = QInputDialog.getInt(self, "自定义缩放", "请输入缩放百分比:", int(self.scale * 100), 10, 2000)
            if ok:
                self.scale = zoom_percent / 100.0
                self.pan_offset = QPoint()
                self.update_display()
                self.statusBar.showMessage(f"缩放: {zoom_percent}%")
    
    def toggle_grid(self):
        self.show_grid = not self.show_grid
        if self.image:
            self.update_display()
            self.statusBar.showMessage(f"{'显示' if self.show_grid else '隐藏'}网格")
    
    def zoom_image(self, factor):
        if self.image:
            self.scale *= factor
            # 限制缩放范围
            if self.scale < 0.1:
                self.scale = 0.1
            elif self.scale > 20.0:
                self.scale = 20.0
            self.update_display()
            self.statusBar.showMessage(f"缩放: {self.scale:.1%}")
    
    def rotate_image(self, angle):
        """旋转图片"""
        if self.image:
            transform = self.image.transformed(QTransform().rotate(angle))
            self.image = transform
            self.pixmap = QPixmap.fromImage(self.image)
            self.rotation = (self.rotation + angle) % 360
            self.reset_view()
            self.statusBar.showMessage(f"已旋转 {angle} 度")
    
    def flip_image(self, horizontal):
        """翻转图片"""
        if self.image:
            if horizontal:
                transform = self.image.mirrored(True, False)
                self.statusBar.showMessage("已水平翻转")
            else:
                transform = self.image.mirrored(False, True)
                self.statusBar.showMessage("已垂直翻转")
            self.image = transform
            self.pixmap = QPixmap.fromImage(self.image)
            self.reset_view()
    
    def update_display(self):
        if self.pixmap:
            # 计算缩放后的大小
            scaled_size = self.pixmap.size() * self.scale
            # 使用SmoothTransformation确保高质量缩放，尤其是放大时
            self.scaled_pixmap = self.pixmap.scaled(scaled_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            # 创建一个临时图像用于绘制
            display_image = QImage(self.image_label.size(), QImage.Format_ARGB32)
            display_image.fill(Qt.white)
            
            painter = QPainter(display_image)
            
            # 绘制缩放后的图像
            draw_pos = QPoint(
                (self.image_label.width() - self.scaled_pixmap.width()) // 2 + self.pan_offset.x(),
                (self.image_label.height() - self.scaled_pixmap.height()) // 2 + self.pan_offset.y()
            )
            painter.drawPixmap(draw_pos, self.scaled_pixmap)
            
            # 绘制图片边界提示
            image_rect = QRect(draw_pos, self.scaled_pixmap.size())
            painter.setPen(QPen(QColor(0, 128, 255), 1, Qt.DashLine))
            painter.drawRect(image_rect)
            
            # 绘制网格
            if self.show_grid and self.scale > 0.5:
                self.draw_grid(painter, draw_pos)
            
            # 绘制裁切矩形
            if self.is_cropping and self.crop_rect:
                painter.setPen(QPen(Qt.red, 2, Qt.DashLine))
                painter.drawRect(self.crop_rect)
            
            # 绘制像素信息
            if self.current_pixel_info:
                font = QFont()
                font.setPointSize(10)
                painter.setFont(font)
                painter.setPen(QColor(255, 255, 255))
                painter.setBrush(QColor(0, 0, 0, 128))
                info_rect = QRect(10, 10, 180, 25)
                painter.drawRect(info_rect)
                painter.drawText(info_rect, Qt.AlignCenter, self.current_pixel_info)
            
            # 绘制缩放比例信息
            font = QFont()
            font.setPointSize(10)
            painter.setFont(font)
            painter.setPen(QColor(255, 255, 255))
            painter.setBrush(QColor(0, 0, 0, 128))
            scale_text = f"缩放: {self.scale:.1%}"
            scale_rect = QRect(10, self.image_label.height() - 35, 120, 25)
            painter.drawRect(scale_rect)
            painter.drawText(scale_rect, Qt.AlignCenter, scale_text)
            
            painter.end()
            
            # 更新标签显示
            self.image_label.setPixmap(QPixmap.fromImage(display_image))
    
    def draw_grid(self, painter, offset):
        grid_color = QColor(128, 128, 128, 100)
        painter.setPen(grid_color)
        
        effective_grid_size = self.grid_size * self.scale
        
        # 绘制垂直线
        for x in range(int(offset.x() % effective_grid_size), self.image_label.width(), int(effective_grid_size)):
            painter.drawLine(x, 0, x, self.image_label.height())
        
        # 绘制水平线
        for y in range(int(offset.y() % effective_grid_size), self.image_label.height(), int(effective_grid_size)):
            painter.drawLine(0, y, self.image_label.width(), y)
    
    def mouse_press_event(self, event):
        if event.button() == Qt.RightButton:
            self.dragging = True
            self.last_pos = event.pos()
        elif event.button() == Qt.LeftButton and self.is_cropping:
            self.start_crop_pos = event.pos()
            self.crop_rect = QRect(self.start_crop_pos, QSize())
    
    def mouse_move_event(self, event):
        # 拖动功能
        if self.dragging and event.buttons() & Qt.RightButton and self.image:
            delta = event.pos() - self.last_pos
            self.pan_offset += delta
            self.last_pos = event.pos()
            self.update_display()
        # 裁切选择
        elif self.is_cropping and event.buttons() & Qt.LeftButton:
            self.crop_rect = QRect(self.start_crop_pos, event.pos()).normalized()
            self.update_display()
        
        # 更新像素信息
        if self.image and self.scaled_pixmap:
            # 计算实际的图像位置
            image_center = QPoint(
                (self.image_label.width() - self.scaled_pixmap.width()) // 2 + self.pan_offset.x(),
                (self.image_label.height() - self.scaled_pixmap.height()) // 2 + self.pan_offset.y()
            )
            
            # 检查鼠标是否在图像上
            image_rect = QRect(image_center, self.scaled_pixmap.size())
            if image_rect.contains(event.pos()):
                # 计算原始图像中的坐标
                orig_x = int((event.pos().x() - image_center.x()) / self.scale)
                orig_y = int((event.pos().y() - image_center.y()) / self.scale)
                
                # 确保坐标在图像范围内
                if 0 <= orig_x < self.image.width() and 0 <= orig_y < self.image.height():
                    # 获取像素颜色
                    color = QColor(self.image.pixel(orig_x, orig_y))
                    hex_color = color.name()
                    
                    # 更新像素信息
                    self.current_pixel_info = f"{orig_x}, {orig_y} | {hex_color}"
                    self.pixel_label.setText(f"坐标: ({orig_x}, {orig_y}) | 颜色: {hex_color}")
                    self.update_display()
                    return
        
        # 如果不在图像上，清除像素信息
        if self.current_pixel_info:
            self.current_pixel_info = ""
            self.pixel_label.setText("坐标: --, 颜色: #----")
            self.update_display()
    
    def mouse_release_event(self, event):
        if event.button() == Qt.RightButton:
            self.dragging = False
    
    def wheel_event(self, event):
        if event.modifiers() & Qt.ControlModifier and self.image:
            # 获取鼠标位置作为缩放中心
            mouse_pos = event.pos()
            
            # 计算鼠标在图像上的相对位置
            if self.scaled_pixmap:
                image_rect = QRect(
                    (self.image_label.width() - self.scaled_pixmap.width()) // 2 + self.pan_offset.x(),
                    (self.image_label.height() - self.scaled_pixmap.height()) // 2 + self.pan_offset.y(),
                    self.scaled_pixmap.width(),
                    self.scaled_pixmap.height()
                )
                
                # 确保鼠标在图像范围内
                if image_rect.contains(mouse_pos):
                    # 计算鼠标在图像上的相对坐标（0.0到1.0）
                    rel_x = (mouse_pos.x() - image_rect.left()) / image_rect.width()
                    rel_y = (mouse_pos.y() - image_rect.top()) / image_rect.height()
                    
                    # 根据当前缩放级别动态调整缩放因子，提高缩放灵敏度
                    if self.scale < 0.5:
                        zoom_factor = 1.3  # 小缩放级别时使用较大的缩放因子
                    elif self.scale < 1.0:
                        zoom_factor = 1.2  # 中等缩放级别时使用中等的缩放因子
                    else:
                        zoom_factor = 1.1  # 大缩放级别时使用较小的缩放因子
                    
                    # 记录缩放前的图像大小
                    old_width = image_rect.width()
                    old_height = image_rect.height()
                    
                    # 处理滚轮事件
                    if event.angleDelta().y() > 0:
                        self.zoom_image(zoom_factor)
                    else:
                        self.zoom_image(1/zoom_factor)
                    
                    # 计算缩放后的图像大小
                    new_width = self.scaled_pixmap.width()
                    new_height = self.scaled_pixmap.height()
                    
                    # 调整偏移量，使鼠标指向的图像位置保持不变
                    delta_x = (new_width - old_width) * rel_x
                    delta_y = (new_height - old_height) * rel_y
                    self.pan_offset -= QPoint(int(delta_x), int(delta_y))
                    
                    self.update_display()
    
    def show_image_properties(self):
        if self.image:
            dialog = QDialog(self)
            dialog.setWindowTitle("图片属性")
            dialog.resize(300, 200)
            
            layout = QFormLayout(dialog)
            
            width_label = QLabel(str(self.image.width()))
            height_label = QLabel(str(self.image.height()))
            size_label = QLabel(f"{self.image.width()} x {self.image.height()} 像素")
            format_label = QLabel(self.image.format().name)
            
            if self.file_path:
                file_size = os.path.getsize(self.file_path)
                file_size_label = QLabel(f"{file_size / 1024:.2f} KB")
                layout.addRow("文件大小:", file_size_label)
            
            layout.addRow("宽度:", width_label)
            layout.addRow("高度:", height_label)
            layout.addRow("尺寸:", size_label)
            layout.addRow("格式:", format_label)
            
            dialog.exec_()
    
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_display()
    
    def key_press_event(self, event):
        """处理键盘事件"""
        if self.is_cropping:
            if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
                # 按Enter键确认裁切
                if self.crop_rect and not self.crop_rect.isEmpty():
                    self.apply_crop()
                self.toggle_cropping()
            elif event.key() == Qt.Key_Escape:
                # 按Esc键取消裁切
                self.crop_rect = None
                self.toggle_cropping()

if __name__ == '__main__':
    # 确保中文显示正常
    import matplotlib
    matplotlib.use('Agg')
    
    app = QApplication(sys.argv)
    window = ImageViewer()
    window.show()
    sys.exit(app.exec_())