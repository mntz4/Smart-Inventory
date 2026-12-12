

# 📦 Smart Inventory & Warehouse Management System

![Project Status](https://img.shields.io/badge/Project_Status-Active-green?style=for-the-badge&logo=git)
![Python](https://img.shields.io/badge/Python-3.x-blue?style=for-the-badge&logo=python)
![Flask](https://img.shields.io/badge/Framework-Flask-black?style=for-the-badge&logo=flask)

A comprehensive Full-Stack inventory management application built with **Python** and **Flask**. This system provides real-time stock tracking, financial planning tools, and data security, serving as a powerful tool for the digital transformation of small to medium-sized enterprises.

## 📸 Screenshots

**Dashboard** – stock value, live profit calculation, audit log and low-stock alerts (red marker)
![Dashboard](screenshots/dashboard.png)

**Dark mode & live search**
![Dark mode and live search](screenshots/dark-mode-search.png)

**Login**
![Login](screenshots/login.png)

---

## 🌟 Key Features

### 📈 Financial Control & Analytics
*   **Live Profit Calculation:** Dynamic real-time calculation of profit per unit during data entry.
*   **Inventory Valuation:** Automatic assessment of total warehouse value on the Dashboard, based on current stock levels and purchase costs.

### ⚡ Smart Management (UX/UI)
*   **Auto-Fetch Mechanism:** Instant retrieval of item details (Name, Prices, Limits) upon entering the SKU/Barcode using the Fetch API.
*   **Quick Inventory Updates:** One-click stock increment/decrement (+/-) buttons directly from the product list.
*   **Live Search:** Real-time product filtering as you type.
*   **Low Stock Alerts:** Visual color-coded indicators for products that fall below safety thresholds.

### 🛡️ Security & Compliance
*   **User Authentication:** Secure Login/Register system with salted password hashing (Werkzeug).
*   **Advanced Audit Log:** Activity tracking of every insert, update, stock change and deletion (who changed what and when).
*   **Adaptive Dark Mode:** Theme switching with automatic preference saving via browser cookies.

---

## 💻 Tech Stack

*   **Backend:** Python 3.10+, Flask
*   **Database:** SQLite3
*   **Frontend:** Modern HTML5, CSS3 (Custom Variables, Glassmorphism), Vanilla JavaScript (ES6+)
*   **Security:** Werkzeug Security Helpers

---

## ⚙️ Installation & Setup

1.  **Clone the Repository:**
    ```bash
    git clone https://github.com/mntz4/Smart-Inventory.git
    cd Smart-Inventory
    ```

2.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Set a secret key (recommended):**
    ```bash
    export SECRET_KEY="your-random-secret"   # Windows: set SECRET_KEY=your-random-secret
    ```
    Without it, a random key is generated on every start and users are logged out on restart.

4.  **Run the Application:**
    ```bash
    python app.py
    ```
    For development with auto-reload and debugger: `FLASK_DEBUG=1 python app.py`
    The app will be available at: http://127.0.0.1:5000
    

