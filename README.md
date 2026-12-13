# SmartPath – Robot tìm đường ngắn nhất

SmartPath là ứng dụng Python mô phỏng robot tìm đường ngắn nhất trên bản đồ 12 × 20 bằng thuật toán BFS. Dự án kết hợp hai chủ đề Chương 5: **Tkinter (5.1)** và **SQLite (5.3)**.


## Chức năng chính

- Chọn bản đồ mẫu, thêm hoặc xóa vật cản, thay đổi điểm đầu và đích.
- Tìm đường ngắn nhất bằng BFS, hiển thị các ô đã duyệt và robot di chuyển từng ô.
- Điều chỉnh tốc độ, tạm dừng, tiếp tục và làm lại.
- Hiển thị số bước, số ô đã duyệt; thông báo khi không có đường đi.
- Tự lưu lịch sử bằng SQLite; hỗ trợ mở lại bản đồ, đổi tên và xóa bản ghi.

## Công nghệ và thuật toán

- **Python:** xử lý dữ liệu và thuật toán BFS.
- **Tkinter:** xây dựng giao diện và mô phỏng robot bằng `after()`.
- **SQLite:** lưu trữ và quản lý lịch sử (CRUD).

BFS sử dụng hàng đợi FIFO để duyệt các ô theo từng lớp khoảng cách, sau đó truy vết ô cha để tìm đường ngắn nhất. Độ phức tạp thời gian và bộ nhớ là O(V + E) và O(V), với V là số đỉnh, E là số cạnh.


## Sinh viên thực hiện

- Họ và tên: Trần Khánh Duy
- Mã sinh viên: B26THKH004
- Lớp: T26CQKH01-B
