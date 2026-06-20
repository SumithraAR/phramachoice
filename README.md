# PharmaChoice

## Overview

PharmaChoice is a web-based pharmacy management system developed using Flask and MySQL. The application enables customers to browse medicines, add products to their cart, place orders, and track order status. Administrators can efficiently manage medicines, categories, inventory, and customer orders through a dedicated dashboard.

## Features

### Customer Module
- User Registration and Login
- Browse medicines by category
- Search available medicines
- View medicine details
- Add medicines to cart
- Update cart quantities
- Place medicine orders
- Track order history
- Manage delivery address

### Admin Module
- Secure admin login
- Dashboard for monitoring pharmacy activities
- Add, update, and delete medicine categories
- Manage medicine inventory
- Monitor stock availability
- Identify low-stock medicines
- Manage customer orders
- Update order status

## System Workflow

1. Customer registers and logs in.
2. Customer browses available medicines.
3. Medicines are added to the shopping cart.
4. Customer confirms the order.
5. Order details are stored in the database.
6. Stock quantity is automatically updated.
7. Admin monitors and manages orders and inventory.

## Technology Stack

### Frontend
- HTML
- CSS
- Bootstrap
- javaScript

### Backend
- Python
- Flask

### Database
- MySQL

### Libraries Used
- Flask
- MySQL Connector
- Werkzeug
- Hashlib

## Project Structure

```text
PharmaChoice/
│
├── app.py
├── templates/
│   ├── admin/
│   ├── customer/
│   ├── login.html
│   └── register.html
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── database/
```

## Installation

### Clone Repository

```bash
git clone https://github.com/SumithraAR/pharmachoice.git
cd pharmachoice
```

### Create Virtual Environment

```bash
python -m venv venv
```

### Activate Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

Linux/Mac:

```bash
source venv/bin/activate
```

### Install Dependencies

```bash
pip install flask mysql-connector-python
```

### Configure Database

Create a MySQL database:

```sql
CREATE DATABASE pharmachoice;
```

Import the required tables and update database credentials in `app.py`.

### Run Application

```bash
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## Future Enhancements

- Online payment gateway integration
- Prescription upload facility
- Medicine recommendation system
- Email and SMS notifications
- Home delivery tracking
- AI-powered medicine search
- Mobile application support

## Learning Outcomes

This project demonstrates the implementation of a complete pharmacy management system using Flask and MySQL, including user authentication, inventory management, shopping cart functionality, order processing, and database integration.

## Author

**Sumithra A R**  
Master of Computer Applications (MCA)  
The National Institute of Engineering, Mysuru

## License

This project is developed for educational and academic purposes.