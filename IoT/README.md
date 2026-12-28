# Smart Lab IoT

Giao diện theo dõi và điều khiển thiết bị theo thời gian thực (Qt Designer, PyQt5, MQTT).

## Chức năng
- Hiển thị nhiệt độ, độ ẩm, ánh sáng, khí gas; vẽ biểu đồ nhiệt độ và độ ẩm
- Bật/tắt đèn, quạt, chỉnh tốc độ quạt; tự bật quạt khi trên 30 °C
- Cảnh báo khí gas, nhật ký sự kiện, phát hiện thiết bị mất kết nối

## Cách chạy
    pip install -r requirements.txt
    python simulator.py     # cửa sổ terminal 1
    python main.py          # cửa sổ terminal 2

Thiết bị được giả lập bằng `simulator.py`. Broker mặc định là broker công cộng
`broker.hivemq.com` (chỉ dùng để demo, không gửi dữ liệu nhạy cảm).
