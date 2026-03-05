# Errix Originals – Your Full-Stack E-commerce Adventure

Welcome to **Errix Originals**, a fully functional e-commerce platform built for the modern shopper. From browsing beautifully curated products to seamless checkout with multiple payment options, Errix Originals is crafted to deliver **style, speed, and simplicity**.

Think of it as the digital storefront that *actually works*, where every click counts and every transaction flows smoothly.

---

## ✨ Features That Shine

**For Shoppers**

* Browse products with vibrant images, prices, and descriptions
* Add, update, or remove items in your cart
* Complete checkout with easy-to-fill forms
* Multiple payment methods:

  * **Monnify** (Card / Bank Transfer)
  * **Pay on Delivery**
* Dynamic shipping rates based on city/state
* Order confirmation page with full summary
* Fully responsive on all devices

**For Admins**

* Add, update, or remove products effortlessly
* Manage orders and track customer info
* Keep stock levels accurate
* Insightful order summaries

**Tech Magic**

* Django backend with REST APIs for smooth data flow
* React + Tailwind CSS frontend for lightning-fast responsiveness
* Monnify API integration for secure payments
* Smart shipping logic based on city/state input
* CSRF-protected forms & notifications

---

## 🛠 Tech Stack

**Backend:** Django 5.x, Django REST Framework, Python 3.14
**Frontend:** React.js, Tailwind CSS, JavaScript (ES6+)
**Database:** SQLite (development) / PostgreSQL (production)
**Payment:** Monnify API

---

## 🚀 Project Setup

### Backend

```bash
# Clone the repo
git clone https://github.com/yourusername/errix-originals.git
cd errix-originals

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Create superuser for admin access
python manage.py createsuperuser

# Start server
python manage.py runserver
```

### Frontend (React + Tailwind)

```bash
cd frontend
npm install
npm start
```

---

## 📦 Usage

### Admin

* Go to `http://127.0.0.1:8000/admin/`
* Add or manage products, view orders, update stock

### Shopper

* Browse and add products to cart
* Fill checkout form with name, email, phone, and address
* Choose payment method
* Confirm order and view order summary

### Shipping Rules

* **Abuja/FCT** → ₦5,000 – ₦6,000
* **Lagos** → ₦8,000 – ₦12,000
* **Major Cities (Port Harcourt, Ibadan, Kano, Enugu)** → ₦9,000 – ₦13,000
* **Remote Areas** → ₦12,000 – ₦18,000

---

## ⚡ API Endpoints

| Endpoint                           | Method    | Purpose                    |
| ---------------------------------- | --------- | -------------------------- |
| `/api/products/`                   | GET       | List products              |
| `/api/cart/`                       | GET, POST | Retrieve/add to cart       |
| `/api/monnify/initialize-payment/` | POST      | Initialize Monnify payment |
| `/api/orders/`                     | POST      | Place order                |

---

## 📝 Environment Variables

Create `.env` in project root:

```ini
SECRET_KEY=your_django_secret_key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
MONNIFY_API_KEY=your_monnify_api_key
MONNIFY_CONTRACT_CODE=your_contract_code
```

---

## 📸 Screenshots

**Homepage**
![Homepage](docs/screenshots/homepage.png)

**Checkout**
![Checkout](docs/screenshots/checkout.png)

**Order Confirmation**
![Order Confirmation](docs/screenshots/order_confirmation.png)

---

## 🚧 Future Improvements

* User authentication (login/signup)
* Wishlist & search functionality
* Email notifications on order placement
* Inventory reporting dashboard

---

## 📬 Contact

**Author:** Onyeka Benedict Omewu (IceBerg)
**Email:** [your.email@example.com](mailto:your.email@example.com)
**GitHub:** [Errix Originals](https://github.com/yourusername/errix-originals)

---

If you want, I can also make a **“storytelling” version** where the README reads like a **brand pitch for your e-commerce site**, not just technical documentation. It would make it stand out on GitHub and feel more like marketing material.

Do you want me to do that?
