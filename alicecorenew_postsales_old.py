from flask import Blueprint, request
import mysql.connector
from flask_cors import cross_origin
import os
from dotenv import load_dotenv

from nepali_datetime import date as nepali_date
import datetime
from .ird.postbillintoird import postbillintoird

from .utils import post_sales_and_create_journal, post_sales_and_create_journal_for_creditbills
load_dotenv()
app_file57 = Blueprint('app_file57', __name__)

@app_file57.route("/postsales_old", methods=["POST"])
@cross_origin()
def stats():
    try:
        mydb = mysql.connector.connect(
            host=os.getenv('host'),
            user=os.getenv('user'),
            password=os.getenv('password'),
            database=os.getenv('database')
        )
        cursor = mydb.cursor(buffered=True)
        data = request.get_json()
        initial_data = data

        # Check if the entry already exists based on the date and Outlet_Name
        cursor.execute(
                "SELECT * FROM tblorderhistory WHERE Date = %s AND bill_no = %s AND Outlet_Name= %s",
                (data["date"], data["bill_No"], data["Outlet_Name"])
        )
        existing_entry = cursor.fetchone()

        # If an existing entry is found, skip the insertion for this record
        if existing_entry:
            # print(f"Skipping date {data['date']} for Outlet {data['Outlet_Name']} (already exists).")
            return({"data": f"Skipping date {data['date']} for Outlet {data['OrderID']} (already exists)."}, 200)

        # Insert data into tblorderhistory
        sql = """INSERT INTO tblorderhistory (Outlet_OrderID, Employee, Table_No, NoOfGuests, Start_Time, End_Time, State, Type, Discounts, Date, bill_no, Total, serviceCharge, VAT, DiscountAmt, PaymentMode, fiscal_year, GuestName, Outlet_Name, billPrintTime, guestID, guestEmail, guestPhone, guestAddress) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        sql2 = f"""INSERT INTO tblorder_detailshistory (order_ID,ItemName,itemRate,Total,ItemType,Description,discountExempt,count)VALUES(%s,%s,%s,%s,%s,%s,%s,%s)"""

        cursor.execute(
            sql,
            (
                data["OrderID"],
                data["Employee"],
                data["TableNo"],
                data["noofGuest"],
                data["start_Time"],
                data["end_Time"],
                data["state"],
                data["type"],
                data["discounts"],
                data["date"],
                data["bill_No"],
                data["Total"],
                data["serviceCharge"],
                data["VAT"],
                data["discountAmt"],
                data["paymentMode"],
                data["fiscal_Year"],
                data["GuestName"],
                data["Outlet_Name"],
                data["billPrintTime"],
                data["guestID"],
                data["guestEmail"],
                data["guestPhone"],
                data["guestAddress"],
            ),
        )
        mydb.commit()

        # Check if the payment mode is 'Credit' and insert into CreditHistory
        if data["paymentMode"] == 'Credit':
            credit_sql = """INSERT INTO CreditHistory (`outetName`, `Date`, `customerName`, `guestID`, `creditState`, `Outlet_OrderID`) VALUES (%s, %s, %s, %s, %s, %s)"""
            cursor.execute(
                credit_sql,
                (data["Outlet_Name"], data["date"], data["GuestName"], data["guestID"], 'InitialEntry', data["OrderID"]),
            )
            mydb.commit()

        # Get the last inserted order ID from tblorderhistory
        cursor.execute(
            f"SELECT idtblorderhistory FROM tblorderhistory ORDER BY idtblorderhistory DESC LIMIT 1;"
        )
        order_history_id = cursor.fetchone()[0]

        # Insert payment data into payment_history for each payment
        for payment_data in data.get("SplitPaymentDetailsList", []):
            payment_sql = """INSERT INTO payment_history (bill_No, paymentMode, paymentAmount, orderHistoryid, FiscalYear) VALUES (%s, %s, %s, %s, %s)"""
            cursor.execute(
                payment_sql,
                (
                    data["bill_No"],
                    payment_data["paymentMode"],
                    payment_data["paymentAmount"],
                    order_history_id,
                    data["fiscal_Year"],
                ),
            )
            mydb.commit()

        cursor.execute(
        f"SELECT idtblorderhistory FROM tblorderhistory order by idtblorderhistory desc limit 1;"
        )
        id = cursor.fetchall()
        for data in data["ItemDetailsList"]:
            data["orderID"] = id[0][0]
            listdata = (
            data["orderID"],
            data["itemName"],
            data["ItemRate"],
            data["total"],
            data["ItemType"],
            data["Description"],
            data["disExempt"],
            data["count"],
            )
            try:
                cursor.execute(sql2, listdata)
                mydb.commit()
            except Exception as e:
                data={"error":str(e)}
                return data,400
        # print("FUnction to be called")

        # if initial_data["paymentMode"] != "Credit":
        #     post_sales_and_create_journal(initial_data)

        # else:
        #     post_sales_and_create_journal_for_creditbills(initial_data)
        # print("FUnction called")

        cursor.execute(
            "SELECT username, password, seller_pan FROM ird_credentials LIMIT 1"
        )
        ird_creds = cursor.fetchone()

        if not ird_creds:
            return {"error": f"No IRD credentials found for outlet {data['Outlet_Name']}"}, 400

        ird_username, ird_password, ird_seller_pan = ird_creds

        # --- Convert AD date to BS string for IRD ---
        ad_date = datetime.datetime.strptime(data["date"], "%Y-%m-%d").date()
        bs_date = nepali_date.from_datetime_date(ad_date)
        bs_date_str = f"{bs_date.year}.{bs_date.month:02d}.{bs_date.day:02d}"

        # Fetch outlet info including bill_prefix
        cursor.execute(
            "SELECT Company_name, bill_prefix, postingToIRD FROM outetNames WHERE Outlet = %s LIMIT 1",
            (data["Outlet_Name"],)
        )
        outlet_info = cursor.fetchone()
        if not outlet_info:
            return {"error": f"Outlet for name {data['Outlet_Name']} not found"}, 400

        company_name, bill_prefix, postingToIRD = outlet_info

        # --- Prepare IRD API payload ---
        cbms_payload = {
            "username": ird_username,
            "password": ird_password,
            "seller_pan": ird_seller_pan,
            "buyer_pan": data.get("buyer_pan", ""),
            "fiscal_year": data["fiscal_Year"],
            "buyer_name": data.get("GuestName", ""),
            "invoice_number": f"{bill_prefix}-{data['bill_No']}",
            "invoice_date": bs_date_str,
            "total_sales": float(data["Total"]),
            "taxable_sales_vat": float(data["Total"]) - float(data["VAT"]),
            "vat": float(data["VAT"]),
            "excisable_amount": 0,
            "excise": 0,
            "taxable_sales_hst": 0,
            "hst": 0,
            "amount_for_esf": 0,
            "esf": 0,
            "export_sales": 0,
            "tax_exempted_sales": 0,
            "isrealtime": True,
            "datetimeClient": datetime.datetime.now().isoformat()
        }
        

        print(cbms_payload)

        if postingToIRD:
            postbillintoird(cbms_payload)

        mydb.close()
        data = {"success": "Data posted successfully"}
        return data
    except Exception as error:
        data = {'error': str(error)}
        return data, 400