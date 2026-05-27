from tkinter import *
from tkinter import ttk, messagebox
import mysql.connector
from datetime import date
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# ---------------- MYSQL CONNECTION ---------------- #
try:
    db = mysql.connector.connect(
        host="localhost",
        user="root",
        password="oviya@123",
        database="electricity_bill_db4",
        autocommit=True
    )
    cursor = db.cursor()
except mysql.connector.Error as err:
    messagebox.showerror("Database Connection Error", f"Failed to connect to MySQL: {err}")
    exit()

# ---------------- HELPER FUNCTIONS ---------------- #
def run_sql(sql, values=None):
    try:
        if values:
            cursor.execute(sql, values)
        else:
            cursor.execute(sql)
        return True
    except mysql.connector.Error as e:
        messagebox.showerror("Database Error", f"SQL Error: {e}")
        return False

def get_customer_dropdown():
    cursor.execute("SELECT customer_id, customer_name FROM customer ORDER BY customer_name")
    data = cursor.fetchall()
    return {f"{row[1]} - ID:{row[0]}": row[0] for row in data}

def calculate_bill_amount(units):
    if units <= 100:
        return 0
    elif units <= 200:
        return round((units - 100) * 2.25, 2)
    elif units <= 400:
        return round(100 * 2.25 + (units - 200) * 4.50, 2)
    else:
        return round(100 * 2.25 + 200 * 4.50 + (units - 400) * 6.50, 2)

# ---------------- MAIN APP FUNCTION ---------------- #
def main_app():
    root = Tk()
    root.title("⚡ Electricity Bill Management System ⚡")
    root.geometry("1450x700")
    root.state('zoomed')
    root.config(bg="#E0FFFF")

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("TNotebook", background="", borderwidth=0)
    style.configure("TNotebook.Tab", background="#FFFFFF", foreground="#666666", font=('Segoe UI', 11, 'bold'), padding=[18, 6], borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", "#0047AB")], foreground=[("selected", "white")])
    style.configure("Treeview", background="white", foreground="#333333", rowheight=26, fieldbackground="white", font=('Segoe UI', 10), borderwidth=0)
    style.configure("Treeview.Heading", background="#0047AB", foreground="white", font=('Segoe UI', 10, 'bold'), relief="flat")

    title_frame = Frame(root, bg="#0047AB", height=50)
    title_frame.pack(side=TOP, fill=X)
    Label(title_frame, text="⚡", font=("Arial", 20), bg="#0047AB", fg="white").pack(side=LEFT, padx=15)
    Label(title_frame, text="ELECTRICITY BILL MANAGEMENT SYSTEM", font=("Segoe UI", 14, "bold"), bg="#0047AB", fg="white").pack(side=LEFT, pady=10)

    notebook = ttk.Notebook(root)
    notebook.pack(pady=5, padx=10, fill=BOTH, expand=True)

    def create_entry(parent, label, var, readonly=False):
        Label(parent, text=label, font=("Segoe UI", 9, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=(5,1))
        entry = Entry(parent, textvariable=var, font=("Segoe UI", 10), width=28,
                      bg="#FFFFFF", fg="#000000", relief=SOLID, bd=1,
                      state='readonly' if readonly else 'normal')
        entry.pack(padx=15, pady=(0,2), ipady=4)
        return entry

    # ============ TAB 0: DASHBOARD ============
    dashboard_tab = Frame(notebook, bg="white")
    notebook.add(dashboard_tab, text=" 📊 Dashboard ")

    def update_dashboard():
        for widget in dashboard_tab.winfo_children():
            widget.destroy()
        stats_frame = Frame(dashboard_tab, bg="white")
        stats_frame.pack(fill=X, pady=15, padx=20)

        cursor.execute("SELECT COUNT(*) FROM customer")
        cust_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM reading")
        read_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM bill")
        bill_count = cursor.fetchone()[0]
        cursor.execute("SELECT COALESCE(SUM(bill_amount), 0) FROM bill WHERE bill_status='Paid'")
        revenue = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM bill WHERE bill_status='Unpaid'")
        unpaid = cursor.fetchone()[0]

        def create_card(parent, icon, title, value, color):
            card = Frame(parent, bg="#F5F5F5", bd=0)
            card.pack(side=LEFT, padx=8, expand=True, fill=BOTH, ipady=6)
            Label(card, text=icon, font=("Arial", 18), bg="#F5F5F5", fg=color).pack(pady=(8,1))
            Label(card, text=title, font=("Segoe UI", 9), bg="#F5F5F5", fg="#666666").pack()
            Label(card, text=str(value), font=("Segoe UI", 20, "bold"), bg="#F5F5F5", fg=color).pack(pady=1)

        create_card(stats_frame, "👥", "Total Customers", cust_count, "#0047AB")
        create_card(stats_frame, "📊", "Total Readings", read_count, "#008000")
        create_card(stats_frame, "💵", "Total Bills", bill_count, "#FF8C00")
        create_card(stats_frame, "💰", "Revenue", f"₹{revenue}", "#008000")
        create_card(stats_frame, "⚠️", "Unpaid Bills", unpaid, "#D32F2F")

    # ============ TAB 1: CUSTOMER ============
    customer_tab = Frame(notebook, bg="white")
    notebook.add(customer_tab, text=" 👥 Customers ")

    cust_id, cust_name, cust_addr, cust_phone, cust_meter = StringVar(), StringVar(), StringVar(), StringVar(), StringVar()

    def fetch_customers():
        for row in cust_table.get_children(): cust_table.delete(row)
        cursor.execute("SELECT * FROM customer ORDER BY customer_id ASC")
        for row in cursor.fetchall(): cust_table.insert('', END, values=row)
        read_cust_combo['values'] = list(get_customer_dropdown().keys())
        bill_cust_combo['values'] = list(get_customer_dropdown().keys())

    def add_customer():
        if cust_name.get() == "" or cust_meter.get() == "":
            messagebox.showerror("Error", "Name and Meter Number are required"); return
        sql = "INSERT INTO customer (customer_name, address, phone, meter_number) VALUES (%s, %s, %s, %s)"
        if run_sql(sql, (cust_name.get(), cust_addr.get(), cust_phone.get(), cust_meter.get())):
            messagebox.showinfo("Success", "Customer Added Successfully"); fetch_customers(); clear_cust(); update_dashboard()

    def update_customer():
        if cust_id.get() == "": messagebox.showerror("Error", "Please select a customer from the table"); return
        sql = "UPDATE customer SET customer_name=%s, address=%s, phone=%s, meter_number=%s WHERE customer_id=%s"
        if run_sql(sql, (cust_name.get(), cust_addr.get(), cust_phone.get(), cust_meter.get(), cust_id.get())):
            messagebox.showinfo("Success", "Customer Updated Successfully"); fetch_customers(); clear_cust()

    def delete_customer():
        if cust_id.get() == "": messagebox.showerror("Error", "Please select a customer from the table"); return
        if messagebox.askyesno("Confirm", "Customer and all related Readings and Bills will be deleted. Are you sure?"):
            try:
                cust_id_val = cust_id.get()
                cursor.execute("DELETE FROM bill WHERE customer_id=%s", (cust_id_val,))
                cursor.execute("DELETE FROM reading WHERE customer_id=%s", (cust_id_val,))
                cursor.execute("DELETE FROM customer WHERE customer_id=%s", (cust_id_val,))
                messagebox.showinfo("Success", "Customer Deleted Successfully")
                fetch_customers(); fetch_readings(); fetch_bills(); clear_cust(); update_dashboard()
            except mysql.connector.Error as e:
                messagebox.showerror("Database Error", f"Delete failed: {e}")

    def get_cust(event):
        selected_row = cust_table.focus()
        if not selected_row: return
        row = cust_table.item(selected_row)['values']
        if row:
            cust_id.set(row[0]); cust_name.set(row[1]); cust_addr.set(row[2]); cust_phone.set(row[3]); cust_meter.set(row[4])

    def clear_cust(): cust_id.set(""); cust_name.set(""); cust_addr.set(""); cust_phone.set(""); cust_meter.set("")

    main_cf = Frame(customer_tab, bg="white")
    main_cf.pack(fill=BOTH, expand=True, padx=10, pady=10)

    cf = Frame(main_cf, bg="white", bd=0)
    cf.pack(side=LEFT, fill=Y, padx=(0,10))
    Label(cf, text="CUSTOMER DETAILS", font=("Segoe UI", 11, "bold"), bg="#0047AB", fg="white").pack(fill=X, pady=(0,6), ipady=4)
    create_entry(cf, "Customer ID", cust_id, readonly=True)
    create_entry(cf, "Name *", cust_name)
    create_entry(cf, "Address", cust_addr)
    create_entry(cf, "Phone", cust_phone)
    create_entry(cf, "Meter Number *", cust_meter)

    btnf = Frame(cf, bg="white"); btnf.pack(pady=10)
    Button(btnf, text="Add", command=add_customer, width=8, bg="#008000", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=0, padx=2, ipady=4)
    Button(btnf, text="Update", command=update_customer, width=8, bg="#0047AB", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=1, padx=2, ipady=4)
    Button(btnf, text="Delete", command=delete_customer, width=8, bg="#D32F2F", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=2, padx=2, ipady=4)
    Button(btnf, text="Clear", command=clear_cust, width=8, bg="#666666", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=3, padx=2, ipady=4)

    tf = Frame(main_cf, bg="white", bd=0)
    tf.pack(side=RIGHT, fill=BOTH, expand=True)
    Label(tf, text="Customer List", font=("Segoe UI", 11, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=6)
    sc = Scrollbar(tf); sc.pack(side=RIGHT, fill=Y, padx=(0,10))
    cust_table = ttk.Treeview(tf, columns=("id","name","addr","phone","meter"), yscrollcommand=sc.set)
    sc.config(command=cust_table.yview)
    for col, txt, w in [("id","ID",50),("name","Name",180),("addr","Address",260),("phone","Phone",130),("meter","Meter No",130)]:
        cust_table.heading(col, text=txt); cust_table.column(col, width=w)
    cust_table['show']='headings'; cust_table.pack(fill=BOTH, expand=1, padx=15, pady=(0,10))
    cust_table.bind("<<TreeviewSelect>>", get_cust)

    # ============ TAB 2: READING ============
    reading_tab = Frame(notebook, bg="white")
    notebook.add(reading_tab, text=" 📊 Readings ")

    read_id, read_cust, read_prev, read_curr, read_units, read_date = StringVar(), StringVar(), StringVar(), StringVar(), StringVar(), StringVar()
    read_date.set(date.today())

    def fetch_readings():
        for row in read_table.get_children(): read_table.delete(row)
        sql = """SELECT r.reading_id, c.customer_name, r.previous_reading, r.current_reading, r.units_used, r.reading_date
                 FROM reading r JOIN customer c ON r.customer_id = c.customer_id ORDER BY r.reading_id ASC"""
        cursor.execute(sql)
        for row in cursor.fetchall(): read_table.insert('', END, values=row)
        read_cust_combo['values'] = list(get_customer_dropdown().keys())

    def calc_units(*args):
        try:
            prev = int(read_prev.get()) if read_prev.get() else 0
            curr = int(read_curr.get()) if read_curr.get() else 0
            units = curr - prev
            read_units.set(str(units) if units >= 0 else "Error")
        except: read_units.set("")

    read_prev.trace("w", calc_units)
    read_curr.trace("w", calc_units)

    def add_reading():
        if read_cust.get() == "" or read_curr.get() == "" or read_prev.get() == "":
            messagebox.showerror("Error", "Customer, Previous and Current Reading are required"); return
        try:
            cust_id_val = int(read_cust.get().split("ID:")[1])
            prev_r = int(read_prev.get()); curr_r = int(read_curr.get()); units = curr_r - prev_r
            if units < 0: messagebox.showerror("Error", "Current Reading cannot be less than Previous Reading"); return
            sql = "INSERT INTO reading (customer_id, previous_reading, current_reading, units_used, reading_date) VALUES (%s, %s, %s, %s, %s)"
            if run_sql(sql, (cust_id_val, prev_r, curr_r, units, read_date.get())):
                messagebox.showinfo("Success", f"Reading Added Successfully. Units Used: {units}"); fetch_readings(); clear_read(); update_dashboard()
        except Exception as e: messagebox.showerror("Error", f"Invalid data: {e}")

    def update_reading():
        if read_id.get() == "": messagebox.showerror("Error", "Select a reading"); return
        try:
            cust_id_val = int(read_cust.get().split("ID:")[1])
            prev_r = int(read_prev.get()); curr_r = int(read_curr.get()); units = curr_r - prev_r
            if units < 0: messagebox.showerror("Error", "Current Reading cannot be less than Previous Reading"); return
            sql = "UPDATE reading SET customer_id=%s, previous_reading=%s, current_reading=%s, units_used=%s, reading_date=%s WHERE reading_id=%s"
            if run_sql(sql, (cust_id_val, prev_r, curr_r, units, read_date.get(), read_id.get())):
                messagebox.showinfo("Success", f"Reading Updated Successfully. Units: {units}"); fetch_readings(); clear_read()
        except Exception as e: messagebox.showerror("Error", f"Invalid data: {e}")

    def delete_reading():
        if read_id.get() == "": messagebox.showerror("Error", "Select a reading"); return
        if messagebox.askyesno("Confirm", "Delete this reading?"):
            try:
                cursor.execute("DELETE FROM reading WHERE reading_id=%s", (read_id.get(),))
                messagebox.showinfo("Success", "Reading Deleted Successfully")
                fetch_readings(); clear_read(); update_dashboard()
            except mysql.connector.Error as e:
                messagebox.showerror("Database Error", f"Delete failed: {e}")

    def get_read(event):
        selected_row = read_table.focus()
        if not selected_row: return
        row = read_table.item(selected_row)['values']
        if row:
            read_id.set(row[0])
            cursor.execute("SELECT customer_id FROM reading WHERE reading_id=%s", (row[0],))
            cust_id_val = cursor.fetchone()[0]
            for k, v in get_customer_dropdown().items():
                if v == cust_id_val: read_cust.set(k); break
            read_prev.set(row[2]); read_curr.set(row[3]); read_units.set(row[4]); read_date.set(row[5])

    def clear_read(): read_id.set(""); read_cust.set(""); read_prev.set(""); read_curr.set(""); read_units.set(""); read_date.set(date.today())

    main_rf = Frame(reading_tab, bg="white")
    main_rf.pack(fill=BOTH, expand=True, padx=10, pady=10)

    rf = Frame(main_rf, bg="white", bd=0)
    rf.pack(side=LEFT, fill=Y, padx=(0,10))
    Label(rf, text="READING DETAILS", font=("Segoe UI", 11, "bold"), bg="#0047AB", fg="white").pack(fill=X, pady=(0,6), ipady=4)
    create_entry(rf, "Reading ID", read_id, readonly=True)
    Label(rf, text="Customer *", font=("Segoe UI", 9, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=(6,1))
    read_cust_combo = ttk.Combobox(rf, textvariable=read_cust, font=("Segoe UI", 10), width=26); read_cust_combo.pack(padx=15, ipady=4)
    create_entry(rf, "Previous Reading *", read_prev)
    create_entry(rf, "Current Reading *", read_curr)
    create_entry(rf, "Units Used (Auto)", read_units, readonly=True)
    create_entry(rf, "Reading Date *", read_date)

    btnrf = Frame(rf, bg="white"); btnrf.pack(pady=10)
    Button(btnrf, text="Add", command=add_reading, width=8, bg="#008000", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=0, padx=2, ipady=4)
    Button(btnrf, text="Update", command=update_reading, width=8, bg="#0047AB", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=1, padx=2, ipady=4)
    Button(btnrf, text="Delete", command=delete_reading, width=8, bg="#D32F2F", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=2, padx=2, ipady=4)

    rtf = Frame(main_rf, bg="white", bd=0)
    rtf.pack(side=RIGHT, fill=BOTH, expand=True)
    Label(rtf, text="Reading History", font=("Segoe UI", 11, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=6)
    rsc = Scrollbar(rtf); rsc.pack(side=RIGHT, fill=Y, padx=(0,10))
    read_table = ttk.Treeview(rtf, columns=("id","cust","prev","curr","units","date"), yscrollcommand=rsc.set); rsc.config(command=read_table.yview)
    for col, txt, w in [("id","ID",50),("cust","Customer",200),("prev","Prev",90),("curr","Curr",90),("units","Units",90),("date","Date",130)]:
        read_table.heading(col, text=txt); read_table.column(col, width=w)
    read_table['show']='headings'; read_table.pack(fill=BOTH, expand=1, padx=15, pady=(0,10))
    read_table.bind("<<TreeviewSelect>>", get_read)

    # ============ TAB 3: BILL ============
    bill_tab = Frame(notebook, bg="white")
    notebook.add(bill_tab, text=" 💵 Bills ")

    bill_id, bill_cust, bill_units, bill_amt, bill_due, bill_status = StringVar(), StringVar(), StringVar(), StringVar(), StringVar(), StringVar()
    bill_due.set("2026-05-15"); bill_status.set("Unpaid")

    def fetch_bills():
        for row in bill_table.get_children(): bill_table.delete(row)
        sql = """SELECT b.bill_id, c.customer_name, b.units_used, b.bill_amount, b.due_date, b.bill_status
                 FROM bill b JOIN customer c ON b.customer_id = c.customer_id ORDER BY b.bill_id ASC"""
        cursor.execute(sql)
        for row in cursor.fetchall(): bill_table.insert('', END, values=row)
        bill_cust_combo['values'] = list(get_customer_dropdown().keys())

    def auto_calc_amount(*args):
        try:
            units = int(bill_units.get())
            amount = calculate_bill_amount(units)
            bill_amt.set(f"{amount}")
        except: bill_amt.set("")

    bill_units.trace("w", auto_calc_amount)

    def add_bill():
        if bill_cust.get() == "" or bill_units.get() == "":
            messagebox.showerror("Error", "Customer and Units are required"); return
        try:
            cust_id_val = int(bill_cust.get().split("ID:")[1])
            units = int(bill_units.get()); amount = calculate_bill_amount(units)
            sql = "INSERT INTO bill (customer_id, units_used, bill_amount, due_date, bill_status) VALUES (%s, %s, %s, %s, %s)"
            if run_sql(sql, (cust_id_val, units, amount, bill_due.get(), bill_status.get())):
                messagebox.showinfo("Success", f"Bill Generated Successfully. Amount: ₹{amount}"); fetch_bills(); clear_bill(); update_dashboard()
        except Exception as e: messagebox.showerror("Error", f"Invalid data: {e}")

    def update_bill():
        if bill_id.get() == "": messagebox.showerror("Error", "Select a bill"); return
        try:
            cust_id_val = int(bill_cust.get().split("ID:")[1])
            units = int(bill_units.get()); amount = calculate_bill_amount(units)
            sql = "UPDATE bill SET customer_id=%s, units_used=%s, bill_amount=%s, due_date=%s, bill_status=%s WHERE bill_id=%s"
            if run_sql(sql, (cust_id_val, units, amount, bill_due.get(), bill_status.get(), bill_id.get())):
                messagebox.showinfo("Success", f"Bill Updated Successfully. Amount: ₹{amount}"); fetch_bills(); clear_bill(); update_dashboard()
        except Exception as e: messagebox.showerror("Error", f"Invalid data: {e}")

    def delete_bill():
        if bill_id.get() == "": messagebox.showerror("Error", "Select a bill"); return
        if messagebox.askyesno("Confirm", "Delete this bill?"):
            if run_sql("DELETE FROM bill WHERE bill_id=%s", (bill_id.get(),)):
                messagebox.showinfo("Success", "Bill Deleted Successfully"); fetch_bills(); clear_bill(); update_dashboard()

    def get_bill(event):
        selected_row = bill_table.focus()
        if not selected_row: return
        row = bill_table.item(selected_row)['values']
        if row:
            bill_id.set(row[0]); bill_units.set(row[2]); bill_amt.set(row[3]); bill_due.set(row[4]); bill_status.set(row[5])
            cursor.execute("SELECT customer_id FROM bill WHERE bill_id=%s", (row[0],))
            cust_id_val = cursor.fetchone()[0]
            for k, v in get_customer_dropdown().items():
                if v == cust_id_val: bill_cust.set(k); break

    def clear_bill(): bill_id.set(""); bill_cust.set(""); bill_units.set(""); bill_amt.set(""); bill_due.set("2026-05-15"); bill_status.set("Unpaid")

    main_bf = Frame(bill_tab, bg="white")
    main_bf.pack(fill=BOTH, expand=True, padx=10, pady=10)

    bf = Frame(main_bf, bg="white", bd=0)
    bf.pack(side=LEFT, fill=Y, padx=(0,10))
    Label(bf, text="BILL DETAILS", font=("Segoe UI", 11, "bold"), bg="#0047AB", fg="white").pack(fill=X, pady=(0,6), ipady=4)
    create_entry(bf, "Bill ID", bill_id, readonly=True)
    Label(bf, text="Customer *", font=("Segoe UI", 9, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=(6,1))
    bill_cust_combo = ttk.Combobox(bf, textvariable=bill_cust, font=("Segoe UI", 10), width=26); bill_cust_combo.pack(padx=15, ipady=4)
    create_entry(bf, "Units Used *", bill_units)
    create_entry(bf, "Bill Amount (Auto)", bill_amt, readonly=True)
    create_entry(bf, "Due Date", bill_due)
    Label(bf, text="Status", font=("Segoe UI", 9, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=(6,1))
    ttk.Combobox(bf, textvariable=bill_status, values=["Paid", "Unpaid"], font=("Segoe UI", 10), width=26).pack(padx=15, ipady=4)

    btnbf = Frame(bf, bg="white"); btnbf.pack(pady=10)
    Button(btnbf, text="Generate", command=add_bill, width=9, bg="#008000", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=0, padx=2, ipady=4)
    Button(btnbf, text="Update", command=update_bill, width=8, bg="#0047AB", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=1, padx=2, ipady=4)
    Button(btnbf, text="Delete", command=delete_bill, width=8, bg="#D32F2F", fg="white", font=("Segoe UI", 9, "bold"), cursor="hand2", relief=FLAT, bd=0).grid(row=0, column=2, padx=2, ipady=4)

    btf = Frame(main_bf, bg="white", bd=0)
    btf.pack(side=RIGHT, fill=BOTH, expand=True)
    Label(btf, text="Bill Records", font=("Segoe UI", 11, "bold"), bg="white", fg="#333333").pack(anchor=W, padx=15, pady=6)
    bsc = Scrollbar(btf); bsc.pack(side=RIGHT, fill=Y, padx=(0,10))
    bill_table = ttk.Treeview(btf, columns=("id","cust","units","amt","due","status"), yscrollcommand=bsc.set); bsc.config(command=bill_table.yview)
    for col, txt, w in [("id","ID",50),("cust","Customer",200),("units","Units",90),("amt","Amount",110),("due","Due Date",130),("status","Status",90)]:
        bill_table.heading(col, text=txt); bill_table.column(col, width=w)
    bill_table['show']='headings'; bill_table.pack(fill=BOTH, expand=1, padx=15, pady=(0,10))
    bill_table.bind("<<TreeviewSelect>>", get_bill)

    fetch_customers()
    fetch_readings()
    fetch_bills()
    update_dashboard()

    root.mainloop()

# ==========================================
# LOGIN WINDOW - PLAIN COLOR (NO BG IMAGE) ✅
# ==========================================
login_root = Tk()
login_root.title("⚡ Electricity Bill - Login")
login_root.geometry("400x500")
login_root.resizable(width=False, height=False)
login_root.configure(bg="#E0FFFF") # Light blue background

# Login Card
login_frame = Frame(login_root, bg="white", bd=2, relief=RIDGE)
login_frame.place(relx=0.5, rely=0.5, anchor="center", width=320, height=380)

# Logo
logo_label = Label(login_frame, text="⚡ BillHub", bg="white", fg="#0047AB", font=("Impact", 26, "bold"))
logo_label.place(x=80, y=25)

title = Label(login_frame, text="Admin Login", bg="white", fg="#333333", font=("Segoe UI", 16, "bold"))
title.place(x=100, y=80)

# Username - EMPTY ✅ NEE TYPE PANNU
Label(login_frame, text="Username", bg="white", fg="#333333", font=("Segoe UI", 10, "bold")).place(x=35, y=130)
username_entry = Entry(login_frame, font=("Segoe UI", 11), bd=1, bg="#F5F5F5", fg="#000000", relief=SOLID)
username_entry.place(x=35, y=155, width=250, height=32)

# Password - EMPTY ✅ NEE TYPE PANNU
Label(login_frame, text="Password", bg="white", fg="#333333", font=("Segoe UI", 10, "bold")).place(x=35, y=200)
password_entry = Entry(login_frame, show="*", font=("Segoe UI", 11), bd=1, bg="#F5F5F5", fg="#000000", relief=SOLID)
password_entry.place(x=35, y=225, width=250, height=32)

# Show Password Button
show_password = False
def toggle_password():
    global show_password
    if show_password:
        password_entry.config(show="*")
        eye_btn.config(text="👁")
        show_password = False
    else:
        password_entry.config(show="")
        eye_btn.config(text="🙈")
        show_password = True

eye_btn = Button(login_frame, text="👁", bg="#F5F5F5", fg="#666666", bd=0, command=toggle_password, cursor="hand2", font=("Arial", 12))
eye_btn.place(x=255, y=227, width=28, height=28)

# Login Function
def login_system():
    username = username_entry.get()
    password = password_entry.get()

    if username == "" or password == "":
        messagebox.showerror("Error", "Please enter Username and Password")
        return

    # Hardcoded login
    if username == "admin" and password == "1234":
        login_root.destroy()
        main_app()
    else:
        # Try DB check
        try:
            cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
            if cursor.fetchone():
                login_root.destroy()
                main_app()
            else:
                messagebox.showerror("Error", "Invalid Username or Password")
        except:
            messagebox.showerror("Error", "Invalid Username or Password\n\nTry: admin / 1234")

# Sign In Button
login_btn = Button(login_frame, text="Sign In", bg="#0047AB", fg="white", activebackground="#003380", font=("Segoe UI", 12, "bold"), bd=0, cursor="hand2", command=login_system)
login_btn.place(x=35, y=290, width=250, height=38)

# Enter key bind
login_root.bind('<Return>', lambda event: login_system())

login_root.mainloop()
db.close()