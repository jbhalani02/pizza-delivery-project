import sqlite3
import csv
import pandas as pd
import datetime

# Connect to SQLite database
conn = sqlite3.connect('pizza_delivery.db')
cursor = conn.cursor()

# Create Tables

cursor.execute('''
CREATE TABLE IF NOT EXISTS Pizza_master (
    PizzaId INTEGER PRIMARY KEY,
    PizzaName TEXT,
    spicy TEXT CHECK (spicy IN ('yes', 'no')),
    cheeze TEXT CHECK (cheeze IN ('yes', 'no')),
    PizzaDescription TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS Pizza_detail (
    PizzaDetailId INTEGER PRIMARY KEY,
    PizzaId INTEGER,
    PizzaSize TEXT,
    Rate REAL,
    FOREIGN KEY(PizzaId) REFERENCES Pizza_master(PizzaId)
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS Customer (
    CustomerId INTEGER PRIMARY KEY,
    Customer_Name TEXT,
    Cust_ContactNo TEXT,
    Customer_Address TEXT
)
''')


cursor.execute('''
CREATE TABLE IF NOT EXISTS Order_master (
    OrderId INTEGER PRIMARY KEY,
    Order_date TEXT,
    Customer_Id INTEGER,
    Status TEXT CHECK (Status IN ('pending', 'completed')),
    FOREIGN KEY(Customer_Id) REFERENCES Customer(CustomerId)
)
''')

cursor.execute('''select * from Order_detail''')
##for row in cursor:
##    print(row)

cursor.execute('''
CREATE TABLE IF NOT EXISTS Order_detail (
    OrderDetailId INTEGER PRIMARY KEY,
    OrderId INTEGER,
    PizzaId INTEGER,
    Qty INTEGER,
    Discount REAL,
    Rate REAL,
    FOREIGN KEY(OrderId) REFERENCES Order_master(OrderId),
    FOREIGN KEY(PizzaId) REFERENCES Pizza_master(PizzaId)
)
''')

##insert data
##function to import csv to sqlite

def import_csv_to_sqlite(csv_file, table_name):
    with open(csv_file,'r') as file :
        reader = csv.reader(file)
        columns = next(reader)
        placeholder = ', '.join(['?'] * len(columns))
        insert_query = f'INSERT INTO {table_name} ({", ".join(columns)}) values({placeholder})'

        for row in reader:
            cursor.execute(insert_query, row)
        conn.commit()

##import_csv_to_sqlite('Pizza_master.csv','Pizza_master')
##import_csv_to_sqlite('Pizza_Detail.csv','Pizza_detail')
##import_csv_to_sqlite('customer.csv','Customer')

##df = pd.read_sql(Pizza_master)

##select = 'select * from Customer'
##cursor.execute(select)
##for row in cursor:
##    print(row)

import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

# Function to update pizza description based on selected pizza

def get_customer():
    cursor.execute('select Customer_Name from Customer')
    return [row[0] for row in cursor.fetchall()]

def get_pizza_name():
    cursor.execute('select PizzaName from Pizza_master')
    return [row[0] for row in cursor.fetchall()]

def get_pizza_size():
    cursor.execute('select distinct(PizzaSize) from Pizza_detail')
    return [row[0] for row in cursor.fetchall()]

def get_pizza_id(pizza_name):
    cursor.execute("SELECT PizzaId FROM Pizza_master WHERE PizzaName = ?", (pizza_name,))
    result = cursor.fetchone()
    
    if result:
        return result[0]  # Return the PizzaId
    else:
        return None  # Return None if no pizza is found with the given name


def fetch_pizza_rate(pizza_name, pizza_size):
    cursor.execute('''SELECT 
                                pm.PizzaName, 
                                pd.PizzaSize, 
                                pd.Rate
                            FROM 
                                Pizza_master pm
                            JOIN 
                                Pizza_detail pd
                            ON 
                                pm.PizzaId = pd.PizzaId
                            WHERE 
                                pm.PizzaName = ? AND pd.PizzaSize = ? ''', (pizza_name, pizza_size))
    result = cursor.fetchone()
    if result:  # If a result is found, return the rate as a float
        return float(result[2])  # result[2] is the Rate
    else:
        return None 

def update_pizza_description(event):
    selected_pizza = pizza_name_combo.get()
    selected_size = pizza_size_combo.get()

    # Fetch pizza description from the database
    cursor.execute('SELECT PizzaDescription FROM Pizza_master WHERE PizzaName = ?', (selected_pizza,))
    description_row = cursor.fetchone()
    description = description_row[0] if description_row else "No description available"
    pizza_description_label.config(text=f"PizzaDescription: {description}")

    rate = fetch_pizza_rate(selected_pizza, selected_size)
    if rate:
        rate_entry.delete(0, 'end')
        rate_entry.insert(0, str(rate))
    else:
        rate_entry.delete(0, 'end')
        rate_entry.insert(0, "Rate not available")
    

def add_to_treeview(event = None):
    date = date_entry.get()
    customer_name = customer_combo.get()
    pizza_name = pizza_name_combo.get()
    pizza_description = pizza_description_label.cget('text')
    pizza_size = pizza_size_combo.get()
    Rate = float(rate_entry.get())
    qty = int(qty_entry.get())

    if "PizzaDescription:" in pizza_description:
        pizza_description = pizza_description.split("PizzaDescription:")[1].strip()

    total_price = qty * Rate
    
##    tree.delete(*tree.get_children())
    if not date or not customer_name or not pizza_name or not pizza_description or not pizza_size or not qty or not Rate:
        print('All fields must be filled in!')
        return

    tree.insert('', 'end', values = (date,customer_name,pizza_name, pizza_description,pizza_size,  Rate,qty, total_price))
    clear()

def on_tree_select(event):
    selected_item = tree.focus()
    if not selected_item:
        return
    values = tree.item(selected_item) ['values']

    # Map the Treeview values back to the form fields
    date_entry.delete(0, 'end')
    date_entry.insert(0, values[0])

    customer_combo.set(values[1])
    pizza_name_combo.set(values[2])
    pizza_description_label.config(text=f"PizzaDescription: {values[3]}")
    pizza_size_combo.set(values[4])

    rate_entry.delete(0, 'end')
    rate_entry.insert(0, values[5])

    qty_entry.delete(0, 'end')
    qty_entry.insert(0, values[6])


def clear(*clicked):
    if clicked:
        tree.selection_remove(tree.focus())

    date_var.set(datetime.date.today().strftime('%Y-%m-%d'))
    customer_combo.set('')
    pizza_name_combo.set('')
    pizza_description_label.config(text='PizzaDescription: ')
    pizza_size_combo.set('')
    rate_entry.delete(0, 'end')
    qty_entry.delete(0, 'end')    


def finalize_order():
    order_date = date_entry.get()
    customer_name = customer_combo.get()

    if not order_date or not customer_name:
        messagebox.showerror("Error", "Please enter all required fields.")
        return

    # Fetch customer_id from the database
    cursor.execute("SELECT CustomerId FROM Customer WHERE Customer_Name = ?", (customer_name,))
    customer_id = cursor.fetchone()[0]

    # Insert into Order Master
    cursor.execute("INSERT INTO Order_master (Order_date, Customer_Id, Status) VALUES (?, ?, ?)",
                   (order_date, customer_id, 'pending'))
    conn.commit()

    # Get the new order ID
    cursor.execute("SELECT last_insert_rowid()")
    order_id = cursor.fetchone()[0]

    selected_items = tree.selection()
    if not selected_items:
        messagebox.showerror("Error", "Please select an item from the order list to finalize.")
        return

    item = selected_items[0]
    values = tree.item(item)['values']

    pizza_name = values[2]
    pizza_size = values[4]

    try:
        qty = int(values[6])
        rate = float(values[5])
    except ValueError:
        messagebox.showerror("Data Error", f"Invalid quantity or rate for pizza '{pizza_name}'")
        return

    pizza_id = get_pizza_id(pizza_name)

    if pizza_id is None:
        messagebox.showerror("Error", f"Pizza '{pizza_name}' not found in the database.")
        return

    cursor.execute("INSERT INTO Order_detail (OrderId, PizzaId, Qty, Discount, Rate) VALUES (?, ?, ?, ?, ?)",
                   (order_id, pizza_id, qty, 0.0, rate))

    conn.commit()

    messagebox.showinfo("Success", "Selected order item finalized successfully!")

    # Delete only the selected item from the Treeview
    tree.delete(item)

    clear()


# Load Pending Orders Function
def load_pending_orders():
    cursor.execute('SELECT o.OrderId, o.Order_date, c.Customer_Name FROM Order_master o JOIN Customer c ON o.Customer_Id = c.CustomerId WHERE o.Status = "pending"')
    orders = cursor.fetchall()

    pending_orders_listbox.delete(0, tk.END)  # Clear the listbox

    for order in orders:
        order_details = f"Order ID: {order[0]}, Date: {order[1]}, Customer: {order[2]}"
        pending_orders_listbox.insert(tk.END, order_details)

# Function to complete selected order
def complete_order():
    # Get the selected order from the listbox
    selected_order = pending_orders_listbox.curselection()
    
    if not selected_order:
        messagebox.showerror("Error", "Please select an order to complete.")
        return
    
    # Get the selected order's details (order ID is embedded in the listbox item text)
    order_details = pending_orders_listbox.get(selected_order)
    order_id = int(order_details.split(",")[0].split(":")[1].strip())  # Extract the OrderId
    
    # Update the order status to 'completed' in the database
    cursor.execute("UPDATE Order_master SET Status = ? WHERE OrderId = ?", ('completed', order_id))
    conn.commit()

    # Remove the completed order from the listbox
    pending_orders_listbox.delete(selected_order)

    # Show success message
    messagebox.showinfo("Success", f"Order {order_id} has been marked as completed.")
    
    # Optionally, reload the pending orders list to reflect the changes
    load_pending_orders()

def delete_all_order_data():
    confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete all order data?")
    if confirm:
        cursor.execute("DELETE FROM Order_detail")
        cursor.execute("DELETE FROM Order_master")
        conn.commit()
        messagebox.showinfo("Success", "All order data has been deleted.")

import matplotlib.pyplot as plt

# 1. Number of pizzas ordered Area-wise
def plot_pizza_orders_by_area():
    cursor.execute('''SELECT Customer_Address, COUNT(*) 
                      FROM Order_master o 
                      JOIN Customer c ON o.Customer_Id = c.CustomerId 
                      JOIN Order_detail od ON o.OrderId = od.OrderId
                      GROUP BY Customer_Address''')
    
    data = cursor.fetchall()
    addresses = [row[0] for row in data]
    pizza_counts = [row[1] for row in data]
    
    plt.bar(addresses, pizza_counts)
    plt.xlabel("Area")
    plt.ylabel("Number of Pizzas Ordered")
    plt.title("Number of Pizzas Ordered Area-wise")
    plt.xticks(rotation=90)
    plt.show()

# 2. Pizza Name vs Number of Orders Month-wise
def plot_pizza_orders_monthwise():
    cursor.execute('''SELECT strftime('%Y-%m', Order_date) AS Month, PizzaName, COUNT(*)
                      FROM Order_master o
                      JOIN Order_detail od ON o.OrderId = od.OrderId
                      JOIN Pizza_master p ON od.PizzaId = p.PizzaId
                      GROUP BY Month, PizzaName''')
    
    data = cursor.fetchall()
    months = list(set(row[0] for row in data))
    pizzas = list(set(row[1] for row in data))
    
    pizza_counts = {pizza: [0] * len(months) for pizza in pizzas}
    
    for row in data:
        month, pizza_name, count = row
        pizza_counts[pizza_name][months.index(month)] = count
    
    for pizza, counts in pizza_counts.items():
        plt.plot(months, counts, label=pizza)
    
    plt.xlabel("Month")
    plt.ylabel("Number of Orders")
    plt.title("Pizza Orders Month-wise")
    plt.legend()
    plt.show()



# Function to fetch maximum and minimum ordered pizzas
def plot_max_min_ordered_pizza():
    # Query to get the total number of orders for each pizza
    cursor.execute('''
    SELECT pm.PizzaName, COUNT(*) AS order_count
    FROM Order_master o
    JOIN Order_detail od ON o.OrderId = od.OrderId
    JOIN Pizza_master pm ON od.PizzaId = pm.PizzaId
    GROUP BY pm.PizzaName
    ORDER BY order_count DESC
    ''')

    data = cursor.fetchall()

    # Find the maximum and minimum ordered pizzas
    if data:
        max_pizza = data[0]  # Pizza with the maximum orders (first row)
        min_pizza = data[-1]  # Pizza with the minimum orders (last row)

        max_pizza_name, max_order_count = max_pizza
        min_pizza_name, min_order_count = min_pizza

        # Plotting the maximum and minimum ordered pizzas
        pizzas = [max_pizza_name, min_pizza_name]
        order_counts = [max_order_count, min_order_count]

        plt.bar(pizzas, order_counts, color=['green', 'red'])
        plt.xlabel('Pizza Name')
        plt.ylabel('Number of Orders')
        plt.title('Maximum and Minimum Ordered Pizza')
        plt.show()
    else:
        print("No order data available.")



##tkinter main view
root = tk.Tk()
root.title('pizza delivery')
root.geometry('1500x700')

root.resizable(False,False)

tk.Label(root, text="Enter Order Date (YYYY-MM-DD)").place(x=10, y=10)
date_entry = tk.Entry(root, state = 'readonly')
date_var = tk.StringVar()
date_var.set(datetime.date.today().strftime('%Y-%m-%d'))
date_entry.config(textvariable=date_var)
date_entry.place(x=200, y=10)


tk.Label(root, text="Select Customer Name").place(x=10, y=50)
customer_combo = ttk.Combobox(root, values = get_customer())
customer_combo.place(x=200,y=50)

tk.Label(root, text="Select Pizza Name").place(x=10, y=100)
pizza_name_combo = ttk.Combobox(root, values = get_pizza_name())
pizza_name_combo.place(x=200, y=100)
pizza_name_combo.bind('<<ComboboxSelected>>', update_pizza_description)

pizza_description_label = tk.Label(root, text="Description: ")
pizza_description_label.place(x=10, y=150)

tk.Label(root, text="Select Pizza Size").place(x=10, y =200)
pizza_size_combo = ttk.Combobox(root, values = get_pizza_size())
pizza_size_combo.place(x=200,y=200)
pizza_size_combo.bind('<<ComboboxSelected>>', update_pizza_description)


##tk.Label(root, text="Rate").grid(row=5, column=0)
rate_label = tk.Label(root, text = 'Rate')
rate_label.place(x=10, y=250)
rate_entry = tk.Entry(root)
rate_entry.place(x=200,y=250)

tk.Label(root, text="Quantity").place(x=10, y =300)
qty_entry = tk.Entry(root)
qty_entry.place(x=200,y=300)

# Add pizza to treeview button
add_to_treeview_button = tk.Button(root, text="Add Pizza", command= add_to_treeview)
add_to_treeview_button.place(x =100, y=350)


# Add Complete Order Button
complete_button = tk.Button(root, text="Complete Order", command=complete_order)
complete_button.place(x =100, y=500)

#pending order button
load_pending_orders_button = tk.Button(root, text="Load Pending Orders", command=load_pending_orders)
load_pending_orders_button.place(x=100, y=450)


### Finalize Order Button
finalize_button = tk.Button(root, text="Finalize Order", command = finalize_order)
finalize_button.place(x=100, y=400)

##delete all records from database
delete_orders_button = tk.Button(root, text="Delete All Orders", command=delete_all_order_data)
delete_orders_button.place(x=100, y=550)

##show graphs
month_wise_button = tk.Button(root, text = 'Month Wise Order', command = plot_pizza_orders_monthwise)
month_wise_button.place(x = 400, y = 600)

max_min_orderwise_button = tk.Button(root, text = 'Max-Min Order',command = plot_max_min_ordered_pizza)
max_min_orderwise_button.place(x = 600, y = 600)

area_wise_button = tk.Button(root, text = ' Order by Area', command = plot_pizza_orders_by_area)
area_wise_button.place(x = 800, y = 600)


# treeview to show added pizzas
tree = ttk.Treeview(root, height = 15,selectmode = 'browse')
tree['columns'] = ('date', 'customer','pizza_name', 'discription','pizza_size', 'Rate',  'qty', 'Total_price')

tree.column('#0',width = 0, stretch = tk.NO)
tree.column('date', anchor = tk.CENTER, width = 120)
tree.column('customer', anchor = tk.CENTER, width = 120)
tree.column('pizza_name', anchor = tk.CENTER, width = 120)
tree.column('discription', anchor = tk.CENTER, width = 120)
tree.column('pizza_size', anchor = tk.CENTER, width = 120)
tree.column('Rate', anchor = tk.CENTER, width = 120)
tree.column('qty', anchor = tk.CENTER, width = 120)
tree.column('Total_price', anchor = tk.CENTER, width = 120)

tree.heading('date', text = 'Date')
tree.heading('customer', text = 'Customer name')
tree.heading('pizza_name', text = 'Name')
tree.heading('discription', text = 'Discription')
tree.heading('pizza_size', text = 'Size')
tree.heading('Rate', text = 'Rate')
tree.heading('qty', text = 'Quentity')
tree.heading('Total_price', text = 'Total Price')

tree.bind("<<TreeviewSelect>>", on_tree_select)


tree.place(x=400, y =10)


# Pending Orders Listbox
tk.Label(root, text="Pending Orders").place(x=500, y=370)
pending_orders_listbox = tk.Listbox(root, width=80, height=10)
pending_orders_listbox.place(x=400, y=400)

# Run the Tkinter main loop
root.mainloop()

conn.commit()




conn.close()

