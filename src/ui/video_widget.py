from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QImage, QPainter, QMouseEvent, QDragEnterEvent, QDropEvent
from PyQt6.QtCore import Qt, QRect, QPoint, pyqtSignal
from typing import Optional

# Android MotionEvent Actions
ACTION_DOWN = 0
ACTION_UP = 1
ACTION_MOVE = 2

class VideoWidget(QWidget):
    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image = None
        self.controller = None
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setMouseTracking(True) # For move events
        self.setAcceptDrops(True)
        self.setStyleSheet("background-color: black;")

        self.last_frame_size = (0, 0)
        self.render_rect = QRect()

    def set_controller(self, controller):
        self.controller = controller

    def set_frame(self, image: QImage):
        """Updates the current frame and triggers a repaint."""
        self._image = image
        if image:
            self.last_frame_size = (image.width(), image.height())
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.GlobalColor.black)

        if self._image and not self._image.isNull():
            target_rect = self.rect()
            scaled_image = self._image.scaled(target_rect.size(),
                                              Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.SmoothTransformation)

            # Center the image
            x = (target_rect.width() - scaled_image.width()) // 2
            y = (target_rect.height() - scaled_image.height()) // 2

            self.render_rect = QRect(x, y, scaled_image.width(), scaled_image.height())
            painter.drawImage(x, y, scaled_image)

    def _map_to_video(self, pos: QPoint):
        """Maps widget coordinates to video coordinates."""
        if self.render_rect.isEmpty() or self.last_frame_size == (0, 0):
            return None

        # Check if inside video area
        if not self.render_rect.contains(pos):
            return None

        rel_x = pos.x() - self.render_rect.x()
        rel_y = pos.y() - self.render_rect.y()

        scale_x = self.last_frame_size[0] / self.render_rect.width()
        scale_y = self.last_frame_size[1] / self.render_rect.height()

        final_x = int(rel_x * scale_x)
        final_y = int(rel_y * scale_y)

        # Clamp
        final_x = max(0, min(final_x, self.last_frame_size[0]))
        final_y = max(0, min(final_y, self.last_frame_size[1]))

        return final_x, final_y

    def mousePressEvent(self, event: QMouseEvent):
        if not self.controller:
            return

        if event.button() == Qt.MouseButton.LeftButton:
            coords = self._map_to_video(event.pos())
            if coords:
                x, y = coords
                self.controller.inject_touch(ACTION_DOWN, 0, x, y,
                                           self.last_frame_size[0], self.last_frame_size[1],
                                           1.0, 1, 1)
        elif event.button() == Qt.MouseButton.RightButton:
            # Right click = Back
            # Inject Back Key
            from src.core.input_controller import AndroidKey
            self.controller.send_key(AndroidKey.KEYCODE_BACK)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if not self.controller:
            return

        if event.button() == Qt.MouseButton.LeftButton:
            coords = self._map_to_video(event.pos())
            # Even if outside, we should send UP if we were dragging?
            # For simplicity, if valid coords or clamp:
            if coords:
                x, y = coords
            else:
                # Clamp to edge if outside
                # TODO: Implement proper drag release handling outside
                return

            self.controller.inject_touch(ACTION_UP, 0, x, y,
                                       self.last_frame_size[0], self.last_frame_size[1],
                                       0.0, 1, 0)

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self.controller:
            return

        # Only handle move if left button is pressed (Drag)
        if event.buttons() & Qt.MouseButton.LeftButton:
            coords = self._map_to_video(event.pos())
            if coords:
                x, y = coords
                self.controller.inject_touch(ACTION_MOVE, 0, x, y,
                                           self.last_frame_size[0], self.last_frame_size[1],
                                           1.0, 0, 1)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path:
                self.file_dropped.emit(file_path)
