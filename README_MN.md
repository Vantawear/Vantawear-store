# Vantawear Store

Flask + SQLite дээр ажиллах Vantawear онлайн дэлгүүр.

## Ажиллуулах
1. Python 3.10+ суулгана.
2. `pip install -r requirements.txt`
3. `ADMIN_PASSWORD` болон `SECRET_KEY` environment variable тохируулна.
4. `python app.py` ажиллуулна.
5. `http://127.0.0.1:5000` дэлгүүр, `/admin/login` админ.

## Render дээр байрлуулах
GitHub repository-г Render Web Service болгон холбоно. Build command: `pip install -r requirements.txt`; Start command: `gunicorn app:app`.
Environment Variables:
- `SECRET_KEY`: урт, санамсаргүй нууц утга
- `ADMIN_PASSWORD`: өөрийн хүчтэй админ нууц үг
- `INSTAGRAM_USERNAME`: `vantawear.mn`

SQLite өгөгдөл хадгалах дискгүй үнэгүй hosting дээр дахин deploy хийхэд reset болох эрсдэлтэй. Байнгын бүтээгдэхүүн хадгалалтад persistent disk эсвэл PostgreSQL ашигла.
