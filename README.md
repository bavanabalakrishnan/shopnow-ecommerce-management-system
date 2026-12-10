# ShopNow E-Commerce Management System

A full-stack e-commerce management system built using **Python Flask and MySQL**, featuring product management, order processing, inventory tracking, payments, shipments, and returns. The project uses advanced database operations, including triggers, functions, and stored procedures.

## Technologies Used
- Python
- Flask
- MySQL
- HTML
- CSS
- JavaScript

## Project Structure

```text
shopnow/
├── app.py
├── config.py
├── run_sql.py
├── requirements.txt
├── db/
│   ├── connection.py
│   └── mysql/
├── routes/
│   ├── admin/
│   ├── auth/
│   ├── cart/
│   ├── orders/
│   ├── payments/
│   ├── products/
│   └── returns/
├── utils/
│   └── decorators.py
├── static/
│   ├── css/
│   └── js/
└── templates/
    ├── admin/
    ├── auth/
    ├── errors/
    ├── orders/
    ├── products/
    └── returns/
```

## Setup and Installation

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Configure database password**

Windows PowerShell:

```powershell
$env:DB_PASSWORD="your_mysql_password"
```

**3. Initialize the database**

```bash
python run_sql.py
```

This creates the database objects and inserts sample data.

**4. Run the application**

```bash
python app.py
```

Open your browser and visit:

```text
http://localhost:5000
```

## Key Features

- Product management
- User authentication
- Shopping cart management
- Order processing
- Inventory tracking
- Payment management
- Shipment management
- Return management
- MySQL triggers, functions, and stored procedures