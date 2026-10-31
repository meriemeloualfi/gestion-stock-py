# Gestion Stock (Django)

Stock management web application built with Django. It manages products, with product
images, and can generate PDF documents.

## Features

- Product management with images (stored in `media/produits`)
- [Stock entries and exits]
- [PDF generation (reports, invoices, receipts)]
- [QR code generation]
- [Arabic text support in documents]
- [User authentication]

## Tech Stack

| Category | Tools |
|----------|-------|
| Language | Python |
| Framework | Django 5.2.1 |
| Forms | django-crispy-forms |
| Database | [SQLite / MySQL] |
| PDF generation | ReportLab, xhtml2pdf, WeasyPrint |
| Images and QR codes | Pillow, qrcode |

## Project Structure

```
gestion-stock-py/
├── gestion/            # Main Django app
├── stock_project/      # Django project settings
├── media/produits/     # Uploaded product images
├── db.sqlite3          # SQLite database
├── manage.py
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.10 or higher
- pip

### Installation

```bash
git clone https://github.com/meriemeloualfi/gestion-stock-py.git
cd gestion-stock-py

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
```

### Run the application

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000 in your browser.

## Author

**Meriem El Oualfi**
GitHub: [@meriemeloualfi](https://github.com/meriemeloualfi)
