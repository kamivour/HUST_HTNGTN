# Báo cáo Logic Analyzer

Thư mục này chỉ chứa các file đầu vào và đầu ra trực tiếp của quá trình build
báo cáo:

- `main.tex`: file điều phối và cấu hình LaTeX chính;
- `chapters/`: các phần nội dung được `main.tex` nạp trực tiếp khi build;
- `main.pdf`: bản PDF được biên dịch gần nhất;
- `images/`: hình ảnh dùng trong báo cáo;
- `refs/`: tài liệu tham khảo và mẫu báo cáo.

Các phần còn lại được tách theo đối tượng sử dụng:

- [agents/](../agents/): bối cảnh và kế hoạch để bàn giao giữa các agent;
- [docs/](../docs/): tài liệu kỹ thuật dành cho thành viên dự án;
- [src/](../src/): mã nguồn sản phẩm và source tham chiếu.

Các đường dẫn bắt đầu bằng `src/`, `docs/`, `agents/` hoặc `report/` trong tài
liệu được hiểu là tính từ thư mục gốc của workspace.

Hình minh họa các board vi điều khiển hiện được lưu tại:

```text
images/mcu/arduino-nano.jpg
images/mcu/esp32-devkit.jpg
images/mcu/raspberry-pi-pico.jpg
images/mcu/stm32-bluepill.jpg
```

Khi dùng ảnh từ nguồn bên ngoài, bổ sung nguồn ảnh vào caption hoặc tài liệu
tham khảo trước khi nộp.

Các công thức mang tính định nghĩa, giới hạn thiết kế hoặc dùng trực tiếp
trong benchmark được làm nổi bật bằng macro `\importantformula{...}` khai báo
trong `main.tex`. Macro giữ nền xanh nhạt, viền xanh và số phương trình ở mép
phải; không dùng cho mọi phép biến đổi trung gian.

## Biên dịch

Từ thư mục gốc của workspace:

```powershell
cd report
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Chạy hai lần để cập nhật đầy đủ mục lục, danh mục hình, danh mục bảng và các
tham chiếu chéo. Kết quả được ghi tại `report/main.pdf`.
