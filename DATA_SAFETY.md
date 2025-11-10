# 🔒 Đảm Bảo An Toàn Dữ Liệu

## ✅ File Gốc KHÔNG BỊ THAY ĐỔI

**Code chỉ ĐỌC file MD, KHÔNG GHI lại vào file gốc.**

### Quy trình xử lý:

1. **Đọc file MD** → Lưu vào biến `content` trong memory
2. **Preprocessing** → Chỉ làm việc trên biến trong memory, KHÔNG modify file gốc
3. **Extract metadata** → Gửi phần quan trọng vào LLM
4. **Lưu kết quả** → Chỉ ghi vào CSV và log file

**File MD gốc trong `Folder_MD/` vẫn còn nguyên vẹn 100%.**

---

## 🧹 Preprocessing - Những Gì Bị Xóa?

Preprocessing chỉ xóa những phần **KHÔNG CẦN THIẾT** cho việc extract metadata:

### 1. **Hình ảnh** (Images)
- ❌ Xóa: `![alt text](image.png)`
- ✅ Giữ lại: Tất cả text content
- **Lý do**: Hình ảnh không cần cho metadata extraction, tiết kiệm token

### 2. **Bảng** (Tables)
- ❌ Xóa: Markdown tables `| col1 | col2 |`
- ✅ Giữ lại: Text mô tả bảng
- **Lý do**: Bảng thường dài và không cần cho metadata

### 3. **URLs và DOIs**
- ❌ Xóa: `https://example.com`, `doi:10.1234/abc`
- ✅ Giữ lại: Tên paper, authors, references
- **Lý do**: URLs/DOIs không cần cho metadata, chỉ cần tên paper

### 4. **Header/Footer của tạp chí**
- ❌ Xóa: "© 2024 IEEE", "Page 1 of 10", "Proceedings of..."
- ✅ Giữ lại: Tất cả nội dung bài báo
- **Lý do**: Header/footer không phải nội dung bài báo

### 5. **Chuẩn hóa UTF-8**
- ✅ Chuyển ký tự đặc biệt sang UTF-8 chuẩn
- **Lý do**: Đảm bảo encoding đúng, không mất dữ liệu

---

## 📊 Những Gì ĐƯỢC GIỮ LẠI

✅ **Tất cả nội dung bài báo:**
- Title, Abstract, Introduction
- Methods, Results, Discussion
- Conclusion, References
- Tất cả text content

✅ **File gốc:**
- File MD gốc trong `Folder_MD/` không bị thay đổi
- Có thể đọc lại bất cứ lúc nào

---

## ⚙️ Tắt Các Tính Năng Xóa (Nếu Cần)

Nếu bạn muốn giữ lại tất cả (kể cả images, tables, URLs), chỉnh sửa `config.json`:

```json
{
  "remove_images": false,
  "remove_tables": false,
  "remove_urls": false,
  "remove_headers_footers": false
}
```

**Lưu ý**: Tắt các tính năng này sẽ tăng token usage và chi phí (nếu dùng paid AI).

---

## 💾 Backup File Gốc (Tùy Chọn)

Nếu muốn backup file gốc trước khi xử lý, có thể:

1. **Copy thủ công**: Copy file vào thư mục backup trước khi chạy
2. **Sử dụng Git**: Commit file trước khi chạy script
3. **Tự động backup**: Có thể thêm tính năng backup tự động (nếu cần)

---

## 🔍 Kiểm Tra File Gốc

Để đảm bảo file gốc không bị thay đổi:

1. **So sánh file size**: File size không đổi
2. **So sánh nội dung**: Mở file trước và sau khi chạy script
3. **Check timestamp**: File modification time không đổi (trừ khi bạn edit thủ công)

---

## ✅ Kết Luận

**Code AN TOÀN 100%:**
- ✅ File gốc không bị modify
- ✅ Chỉ xóa những phần không cần thiết (images, tables, URLs, headers)
- ✅ Tất cả nội dung bài báo được giữ lại
- ✅ Có thể tắt các tính năng xóa nếu cần
- ✅ File gốc luôn có thể đọc lại

**Bạn có thể yên tâm sử dụng!** 🎉

