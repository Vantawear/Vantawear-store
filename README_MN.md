# Vantawear Store

Flask + SQLite суурьтай дэлгүүрийн систем. Бараа үзүүлэх, сагсанд олон бараа/размер нэмэх, захиалга бүртгэх, админ хэсгээс бараа болон төлбөрийн мэдээлэл удирдах боломжтой.

## Шинэчилсэн боломжууд
- Олон бараа, олон размерыг нэг сагсанд нэмнэ.
- Сагсны нийт үнийг автоматаар тооцно.
- Захиалга сервер дээр бүртгэгдэнэ.
- Захиалгын дараа Instagram DM нээх товч болон хуулж илгээх захиалгын текст гарна.
- Админ хэсэгт Instagram username, банкны мэдээллийг тохируулна.

## Instagram DM-ийн хязгаарлалт
Ердийн Instagram холбоос нь мессежийг автоматаар илгээж чадахгүй. Хэрэглэгч захиалгын текстийг хуулж, DM нээгээд өөрөө paste хийж илгээнэ. Instagram username-ийг админ хэсэгт `@` тэмдэггүй оруулна.

## Local run
Python 3.10+:
```bash
python -m venv .venv
pip install -r requirements.txt
```
Run:
```bash
# Linux/macOS
export SECRET_KEY="long-random-secret"
export ADMIN_PASSWORD="your-strong-admin-password"
python app.py
```
Windows PowerShell:
```powershell
$env:SECRET_KEY="long-random-secret"
$env:ADMIN_PASSWORD="your-strong-admin-password"
python app.py
```
Open `http://127.0.0.1:5000`; admin at `/admin/login`.

## Анхаарах зүйл
- Банкны шилжүүлгийг автоматаар шалгахгүй; эзэн дансаар гараар баталгаажуулна.
- Нийтлэхдээ HTTPS, найдвартай hosting, persistent database/backup ашигла.
- `SECRET_KEY`, `ADMIN_PASSWORD`-ийг GitHub кодонд бүү бич; hosting-ийн environment variables-д тохируул.
- Нийтийн хэрэглээнд rate limiting, CSRF хамгаалалт, зураг upload-ийн илүү нарийн шалгалт нэмж production security review хий.
- Захиалагчийн нэр, утас, хаягийг зөвхөн захиалга биелүүлэхэд ашиглаж, хамгаал.
- Насанд хүрээгүй бол hosting, төлбөрийн болон бизнесийн бүртгэлийг асран хамгаалагчтай хамт хий.
