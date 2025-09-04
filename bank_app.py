import streamlit as st
import mysql.connector
import pandas as pd
from decimal import Decimal

# ------------------ Database Setup ------------------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",          
        password="Root@123",  
        database="bank_management"
    )

def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE,
                password VARCHAR(255),
                balance DECIMAL(12,2) DEFAULT 0.00)""")

    c.execute("""CREATE TABLE IF NOT EXISTS transactions (
                txn_id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                type VARCHAR(20),
                amount DECIMAL(12,2),
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id))""")

    conn.commit()
    conn.close()

# ------------------ User Functions ------------------
def register_user(username, password):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username,password) VALUES (%s,%s)", (username,password))
        conn.commit()
        return True
    except mysql.connector.IntegrityError:
        return False
    finally:
        conn.close()

def login_user(username, password):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username,password))
    data = c.fetchone()
    conn.close()
    return data

def get_balance(user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id=%s", (user_id,))
    balance = c.fetchone()[0]
    conn.close()
    return Decimal(balance)

def update_balance(user_id, amount, txn_type):
    conn = get_connection()
    c = conn.cursor()
    balance = get_balance(user_id)

    # Convert float input to Decimal
    amount = Decimal(str(amount))

    if txn_type == "Deposit":
        balance += amount
    elif txn_type == "Withdraw":
        if amount > balance:
            conn.close()
            return False
        balance -= amount

    c.execute("UPDATE users SET balance=%s WHERE user_id=%s", (balance, user_id))
    c.execute("INSERT INTO transactions (user_id,type,amount) VALUES (%s,%s,%s)", (user_id, txn_type, amount))
    conn.commit()
    conn.close()
    return True

def get_transactions(user_id):
    conn = get_connection()
    query = "SELECT type, amount, timestamp FROM transactions WHERE user_id=%s ORDER BY timestamp DESC"
    df = pd.read_sql(query, conn, params=(user_id,))
    conn.close()
    return df

# ------------------ Streamlit App ------------------
def main():
    st.title("🏦 Bank Account Management System")

    # if user is already logged in → go to dashboard
    if "user_id" in st.session_state:
        banking_dashboard(st.session_state.user_id, st.session_state.username)
        return  

    menu = ["Home","Register","Login"]
    choice = st.sidebar.selectbox("Menu",menu)

    if choice == "Home":
        st.subheader("Welcome to Smart Bank System")
        st.write("👉 For Register or Login to continue (Click on Sidebar >>)")

    elif choice == "Register":
        st.subheader("Create New Account")
        new_user = st.text_input("Username")
        new_pass = st.text_input("Password", type="password")
        if st.button("Register"):
            if register_user(new_user,new_pass):
                st.success("Account created successfully! Now you can login.")
            else:
                st.error("Username already exists.")

    elif choice == "Login":
        st.subheader("Login to Your Account")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            user = login_user(username,password)
            if user:
                st.session_state.user_id = user[0]
                st.session_state.username = username
                st.success(f"Welcome {username}!")
                st.rerun()
            else:
                st.error("Invalid Username/Password")

# ------------------ Dashboard ------------------
def banking_dashboard(user_id, username):
    st.sidebar.subheader(f"👤 Logged in as {username}")
    options = ["Check Balance","Deposit","Withdraw","Passbook","Feedback","Exit"]
    choice = st.sidebar.radio("Select Operation",options)

    if choice == "Check Balance":
        bal = get_balance(user_id)
        st.info(f"💰 Your Current Balance: ₹ {float(bal):,.2f}")

    elif choice == "Deposit":
        amt = st.number_input("Enter amount to deposit",min_value=1.0,step=100.0)
        if st.button("Deposit"):
            update_balance(user_id, amt, "Deposit")
            st.success(f"₹ {amt:.2f} Deposited Successfully!")
            st.rerun()

    elif choice == "Withdraw":
        amt = st.number_input("Enter amount to withdraw",min_value=1.0,step=100.0)
        if st.button("Withdraw"):
            if update_balance(user_id, amt, "Withdraw"):
                st.success(f"₹ {amt:.2f} Withdrawn Successfully!")
            else:
                st.error("❌ Insufficient Balance")
            st.rerun()

    elif choice == "Passbook":
        st.subheader("📖 Transaction History")
        df = get_transactions(user_id)
        if not df.empty:
            st.dataframe(df)
        else:
            st.info("No transactions yet.")

    elif choice == "Feedback":
        fb = st.text_area("Enter your feedback here")
        if st.button("Submit Feedback"):
            st.success("✅ Thank you for your feedback!")

    elif choice == "Exit":
        st.session_state.clear()
        st.warning("You have logged out successfully.")
        st.rerun()

# ------------------ Run App ------------------
if __name__ == "__main__":
    init_db()
    main()
