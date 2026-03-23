import os
import sys

from PyQt5.QtCore import QPoint, QPointF, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class ImageCanvas(QWidget):
    point_clicked = pyqtSignal(QPoint)
    mouse_position_changed = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = QPixmap()
        self._crosshair_pos = None
        self._first_point = None
        self._second_point = None
        self._current_point = None
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def has_image(self):
        return not self._pixmap.isNull()

    def pixmap(self):
        return self._pixmap

    def load_image(self, image_path):
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            raise ValueError(f"无法加载图片: {image_path}")
        self._pixmap = pixmap
        self._crosshair_pos = None
        self.setFixedSize(self._pixmap.size())
        self.setCursor(Qt.BlankCursor)
        self.update()

    def set_points(self, first_point, second_point, current_point):
        self._first_point = first_point
        self._second_point = second_point
        self._current_point = current_point
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(30, 30, 30))

        if not self.has_image():
            painter.setPen(QColor(220, 220, 220))
            painter.drawText(self.rect(), Qt.AlignCenter, "打开图片后开始标定")
            return

        painter.drawPixmap(0, 0, self._pixmap)
        self._draw_point(painter, self._first_point, "P1", QColor(255, 193, 7))
        self._draw_point(painter, self._second_point, "P2", QColor(0, 200, 83))
        self._draw_point(painter, self._current_point, "M", QColor(244, 67, 54))

        if self._first_point and self._second_point:
            baseline_pen = QPen(QColor(0, 200, 83, 180))
            baseline_pen.setWidth(0)
            painter.setPen(baseline_pen)
            painter.drawLine(self._first_point, self._second_point)

        if self._first_point and self._current_point:
            measure_pen = QPen(QColor(244, 67, 54, 160))
            measure_pen.setWidth(0)
            painter.setPen(measure_pen)
            painter.drawLine(self._first_point, self._current_point)

        if self._crosshair_pos is not None:
            self._draw_crosshair(painter, self._crosshair_pos)

    def mouseMoveEvent(self, event):
        if not self.has_image():
            return
        pos = event.pos()
        if self.rect().contains(pos):
            self._crosshair_pos = pos
            self.mouse_position_changed.emit(QPoint(pos))
            self.update()

    def leaveEvent(self, event):
        self._crosshair_pos = None
        self.mouse_position_changed.emit(None)
        self.update()

    def mousePressEvent(self, event):
        if not self.has_image():
            return
        if event.button() == Qt.LeftButton and self.rect().contains(event.pos()):
            self.point_clicked.emit(QPoint(event.pos()))

    def _draw_crosshair(self, painter, pos):
        x = pos.x()
        y = pos.y()

        outer_pen = QPen(QColor(0, 0, 0, 200))
        outer_pen.setWidth(0)
        painter.setPen(outer_pen)
        painter.drawLine(x, 0, x, self.height())
        painter.drawLine(0, y, self.width(), y)
        painter.drawEllipse(pos, 5, 5)

        inner_pen = QPen(QColor(64, 255, 255, 220))
        inner_pen.setWidth(0)
        painter.setPen(inner_pen)
        painter.drawLine(x, 0, x, self.height())
        painter.drawLine(0, y, self.width(), y)
        painter.drawEllipse(pos, 4, 4)

    def _draw_point(self, painter, point, label, color):
        if point is None:
            return

        marker_pen = QPen(QColor(0, 0, 0, 180))
        marker_pen.setWidth(0)
        painter.setPen(marker_pen)
        painter.setBrush(color)
        painter.drawEllipse(point, 4, 4)

        text = f"{label} ({point.x()}, {point.y()})"
        text_rect = painter.fontMetrics().boundingRect(text).adjusted(-4, -2, 4, 2)
        text_rect.moveTopLeft(point + QPoint(8, -text_rect.height() - 4))

        painter.fillRect(text_rect, QColor(0, 0, 0, 170))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(text_rect, Qt.AlignCenter, text)


class MagnifierWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = QPixmap()
        self._focus_point = None
        self._zoom_factor = 12
        self._panel_size = 260
        self.setFixedSize(self._panel_size, self._panel_size)

    def set_source(self, pixmap, point):
        self._pixmap = pixmap
        self._focus_point = point
        self.update()

    def set_zoom_factor(self, zoom_factor):
        self._zoom_factor = zoom_factor
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(24, 24, 24))

        if self._pixmap.isNull() or self._focus_point is None:
            painter.setPen(QColor(220, 220, 220))
            painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
            painter.drawText(self.rect(), Qt.AlignCenter, "鼠标移到图片上后显示局部放大")
            return

        source_size = self._source_size()
        sample_radius = source_size // 2
        source_rect = QRectF(
            self._focus_point.x() - sample_radius,
            self._focus_point.y() - sample_radius,
            source_size,
            source_size,
        )
        target_rect = QRectF(0, 0, self.width(), self.height())

        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        painter.drawPixmap(target_rect, self._pixmap, source_rect)
        self._draw_grid(painter, source_size)
        self._draw_crosshair(painter)
        self._draw_frame(painter)

    def _draw_grid(self, painter, source_size):
        cell = self.width() / source_size
        grid_pen = QPen(QColor(255, 255, 255, 55))
        grid_pen.setWidth(0)
        painter.setPen(grid_pen)

        for index in range(source_size + 1):
            offset = index * cell
            painter.drawLine(QPointF(offset, 0), QPointF(offset, self.height()))
            painter.drawLine(QPointF(0, offset), QPointF(self.width(), offset))

    def _draw_crosshair(self, painter):
        center_x = self.width() / 2
        center_y = self.height() / 2

        outer_pen = QPen(QColor(0, 0, 0, 220))
        outer_pen.setWidth(0)
        painter.setPen(outer_pen)
        painter.drawLine(QPointF(center_x, 0), QPointF(center_x, self.height()))
        painter.drawLine(QPointF(0, center_y), QPointF(self.width(), center_y))

        inner_pen = QPen(QColor(255, 64, 64, 235))
        inner_pen.setWidth(0)
        painter.setPen(inner_pen)
        painter.drawLine(QPointF(center_x, 0), QPointF(center_x, self.height()))
        painter.drawLine(QPointF(0, center_y), QPointF(self.width(), center_y))

    def _draw_frame(self, painter):
        frame_pen = QPen(QColor(210, 210, 210))
        frame_pen.setWidth(1)
        painter.setPen(frame_pen)
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))

    def _source_size(self):
        source_size = max(9, int(round(self._panel_size / self._zoom_factor)))
        if source_size % 2 == 0:
            source_size += 1
        return source_size


class MainWindow(QMainWindow):
    def __init__(self, default_dir):
        super().__init__()
        self.default_dir = default_dir
        self.image_path = None
        self.first_point = None
        self.second_point = None
        self.current_point = None

        self.setWindowTitle("Y 轴差值比例标定工具")
        self.resize(1460, 860)

        self.canvas = ImageCanvas()
        self.canvas.point_clicked.connect(self.handle_canvas_click)
        self.canvas.mouse_position_changed.connect(self.handle_mouse_move)

        scroll_area = QScrollArea()
        scroll_area.setWidget(self.canvas)
        scroll_area.setWidgetResizable(False)
        scroll_area.setAlignment(Qt.AlignCenter)
        scroll_area.setBackgroundRole(self.canvas.backgroundRole())

        self.magnifier = MagnifierWidget()
        self.zoom_spin = QSpinBox()
        self.zoom_spin.setRange(4, 30)
        self.zoom_spin.setValue(12)
        self.zoom_spin.setSuffix(" x")
        self.zoom_spin.valueChanged.connect(self.handle_zoom_changed)

        open_button = QPushButton("打开图片")
        open_button.clicked.connect(self.open_image)

        reset_button = QPushButton("重置标定")
        reset_button.clicked.connect(self.reset_measurement)

        clear_measure_button = QPushButton("清空当前测量点")
        clear_measure_button.clicked.connect(self.clear_current_measurement)

        button_layout = QHBoxLayout()
        button_layout.addWidget(open_button)
        button_layout.addWidget(reset_button)
        button_layout.addWidget(clear_measure_button)
        button_layout.addStretch(1)

        self.image_label = QLabel("-")
        self.hover_label = QLabel("-")
        self.first_label = QLabel("-")
        self.second_label = QLabel("-")
        self.current_label = QLabel("-")
        self.baseline_label = QLabel("-")
        self.ratio_label = QLabel("-")
        self.formula_label = QLabel("dy = y(P1) - y(M), ratio = dy / (y(P1) - y(P2))")
        self.zoom_hint_label = QLabel()
        self.zoom_hint_label.setWordWrap(True)
        self.note_label = QLabel(
            "点击顺序: 第 1 次为较低点 P1, 第 2 次为基线终点 P2, 之后点击任意点作为测量点 M。"
        )
        self.note_label.setWordWrap(True)

        zoom_layout = QFormLayout()
        zoom_layout.addRow("局部放大", self.magnifier)
        zoom_layout.addRow("放大倍数", self.zoom_spin)

        info_layout = QFormLayout()
        info_layout.addRow("当前图片", self.image_label)
        info_layout.addRow("鼠标位置", self.hover_label)
        info_layout.addRow("第一个点 P1", self.first_label)
        info_layout.addRow("第二个点 P2", self.second_label)
        info_layout.addRow("测量点 M", self.current_label)
        info_layout.addRow("基线差值", self.baseline_label)
        info_layout.addRow("比例结果", self.ratio_label)
        info_layout.addRow("换算公式", self.formula_label)

        info_panel = QWidget()
        info_panel_layout = QVBoxLayout(info_panel)
        info_panel_layout.addLayout(button_layout)
        info_panel_layout.addLayout(zoom_layout)
        info_panel_layout.addWidget(self.zoom_hint_label)
        info_panel_layout.addSpacing(8)
        info_panel_layout.addLayout(info_layout)
        info_panel_layout.addWidget(self.note_label)
        info_panel_layout.addStretch(1)

        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        main_layout.addWidget(scroll_area, stretch=1)
        main_layout.addWidget(info_panel, stretch=0)
        self.setCentralWidget(main_widget)

        self.statusBar().showMessage("打开图片后开始。")
        self._refresh_zoom_hint()
        self._try_load_default_image()
        self._refresh_info()

    def _try_load_default_image(self):
        default_candidates = ["1.png", "1.jpg", "1.jpeg", "1.bmp"]
        for file_name in default_candidates:
            candidate = os.path.join(self.default_dir, file_name)
            if os.path.exists(candidate):
                self.load_image(candidate)
                return

    def open_image(self):
        image_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择图片",
            self.default_dir,
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)",
        )
        if image_path:
            self.load_image(image_path)

    def load_image(self, image_path):
        try:
            self.canvas.load_image(image_path)
        except ValueError as exc:
            QMessageBox.critical(self, "加载失败", str(exc))
            return

        self.image_path = image_path
        self.reset_measurement(update_status=False)
        self.image_label.setText(image_path)
        self._update_magnifier(None)
        self.statusBar().showMessage("图片已加载，先点击较低点 P1。")
        self.setWindowTitle(f"Y 轴差值比例标定工具 - {os.path.basename(image_path)}")

    def reset_measurement(self, update_status=True):
        self.first_point = None
        self.second_point = None
        self.current_point = None
        self.canvas.set_points(None, None, None)
        self._refresh_info()
        if update_status:
            self.statusBar().showMessage("已重置标定，请重新点击 P1。")

    def clear_current_measurement(self):
        self.current_point = None
        self.canvas.set_points(self.first_point, self.second_point, self.current_point)
        self._refresh_info()
        self.statusBar().showMessage("当前测量点已清空，仍保留 P1/P2 基线。")

    def handle_mouse_move(self, point):
        if point is None:
            self.hover_label.setText("-")
        else:
            self.hover_label.setText(self._format_point(point))
        self._update_magnifier(point)

    def handle_zoom_changed(self, value):
        self.magnifier.set_zoom_factor(value)
        self._refresh_zoom_hint()

    def handle_canvas_click(self, point):
        if self.first_point is None:
            self.first_point = point
            self.current_point = point
            self.statusBar().showMessage("P1 已记录，请点击第二个点 P2 建立基线。")
        elif self.second_point is None:
            self.second_point = point
            self.current_point = point
            baseline = self._baseline_delta()
            if baseline == 0:
                self.statusBar().showMessage("P1 和 P2 的 y 坐标相同，比例不可计算。请重置后重新标定。")
            elif baseline < 0:
                self.statusBar().showMessage("当前基线为负值，说明 P2 位于 P1 下方。程序仍按有符号比例计算。")
            else:
                self.statusBar().showMessage("基线已建立，后续点击任意点即可测量比例。")
        else:
            self.current_point = point
            self.statusBar().showMessage(f"已更新测量点。{self._ratio_text()}")

        self.canvas.set_points(self.first_point, self.second_point, self.current_point)
        self._refresh_info()

    def _update_magnifier(self, point):
        if point is None:
            self.magnifier.set_source(QPixmap(), None)
            return
        self.magnifier.set_source(self.canvas.pixmap(), point)

    def _refresh_info(self):
        self.first_label.setText(self._format_point(self.first_point))
        self.second_label.setText(self._format_point(self.second_point))
        self.current_label.setText(self._format_point(self.current_point))

        baseline = self._baseline_delta()
        if baseline is None:
            self.baseline_label.setText("-")
        else:
            self.baseline_label.setText(
                f"{baseline} px  (y(P1) - y(P2) = {self.first_point.y()} - {self.second_point.y()})"
            )

        self.ratio_label.setText(self._ratio_text())

        if self.first_point and self.second_point and baseline is not None and baseline < 0:
            self.note_label.setText(
                "警告: 你设置的 P2 在 P1 下方，因此分母为负值。程序仍使用 ratio = dy / baseline 的有符号定义。"
            )
        else:
            self.note_label.setText(
                "点击顺序: 第 1 次为较低点 P1, 第 2 次为基线终点 P2, 之后点击任意点作为测量点 M。"
            )

    def _refresh_zoom_hint(self):
        source_size = self.magnifier._source_size()
        self.zoom_hint_label.setText(
            f"局部放大当前取鼠标附近 {source_size}x{source_size} 像素，中心红十字对应当前鼠标像素。"
        )

    def _ratio_text(self):
        if self.first_point is None:
            return "-"
        if self.current_point is None:
            if self.second_point is None:
                return "等待 P2 建立基线"
            return "等待新的测量点 M"

        delta = self.first_point.y() - self.current_point.y()
        baseline = self._baseline_delta()
        if baseline is None:
            return f"dy = {delta} px，等待 P2 建立基线"
        if baseline == 0:
            return f"dy = {delta} px，无法计算比例（基线为 0）"

        ratio = delta / baseline
        return f"dy = {delta} px, ratio = {ratio:.6f} ({ratio * 100:.2f}%)"

    def _baseline_delta(self):
        if self.first_point is None or self.second_point is None:
            return None
        return self.first_point.y() - self.second_point.y()

    @staticmethod
    def _format_point(point):
        if point is None:
            return "-"
        return f"({point.x()}, {point.y()})"


def main():
    app = QApplication(sys.argv)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    window = MainWindow(base_dir)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
