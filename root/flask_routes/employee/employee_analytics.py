# from flask import Blueprint, jsonify, request
# import mysql.connector
# import os
# from dotenv import load_dotenv
# from flask_cors import cross_origin
# from root.auth.check import token_auth

# load_dotenv()

# app_file104 = Blueprint('app_file104', __name__)

# @app_file104.route("/employee-analytics", methods=["POST"])
# @cross_origin()
# def get_employee_sales():
#     try:
#         data = request.get_json()

#         # Token validation
#         if not data or "token" not in data or not data["token"]:
#             return jsonify({"error": "No token provided."}), 400

#         token = data["token"]
#         if not token_auth(token):
#             return jsonify({"error": "Invalid token."}), 400

#         # Date and outlet validation
#         dateStart = data.get("startDate")
#         dateEnd = data.get("endDate")
#         outlet = data.get("outlet")

#         if not dateStart or not dateEnd or not outlet:
#             return jsonify({"error": "Missing 'startDate', 'endDate' or 'outlet' in request body"}), 400

#         startDatetime = f"{dateStart} 12:00 AM"
#         endDatetime = f"{dateEnd} 11:59 PM"

#         mydb = mysql.connector.connect(
#             host=os.getenv('host'),
#             user=os.getenv('user'),
#             password=os.getenv('password'),
#             database=os.getenv('database')
#         )
#         cursor = mydb.cursor(dictionary=True)

#         # Main employee analytics query
#         query = """
#             SELECT 
#                 oh.Employee,
#                 COALESCE(SUM(CASE WHEN (oh.PaymentMode = 'Complimentary' OR oh.PaymentMode = 'Non Chargeable') THEN oh.Total END), 0) AS Complimentary_Sales,
#                 COALESCE(SUM(CASE WHEN oh.Type = 'Banquet' THEN oh.Total END), 0) AS Banquet_Sales,
#                 COALESCE(SUM(CASE WHEN oh.bill_no != '' THEN oh.DiscountAmt END), 0) AS Discounts_Sales,
#                 COALESCE(SUM(CASE WHEN od.ItemType = 'Food' THEN od.Total END), 0) AS Food_Sales,
#                 COALESCE(SUM(CASE WHEN od.ItemType = 'Beverage' THEN od.Total END), 0) AS Beverage_Sales,
#                 COALESCE(SUM(oh.NoOfGuests), 0) AS noOfGuests,
#                 COALESCE(SUM(CASE WHEN oh.Type = 'Dine-In' AND oh.bill_no != '' THEN (oh.Total - oh.VAT - oh.serviceCharge) ELSE 0 END), 0) AS DineInSales,
#                 COALESCE(SUM(CASE WHEN oh.Type = 'Order' AND oh.bill_no != '' THEN (oh.Total - oh.VAT - oh.serviceCharge) ELSE 0 END), 0) AS TakeawaySales,
#                 COALESCE(SUM(CASE WHEN oh.Type = 'Banquet' AND oh.bill_no != '' THEN (oh.Total - oh.VAT - oh.serviceCharge) ELSE 0 END), 0) AS BanquetSales,
#                 COALESCE(SUM(oh.Total - oh.VAT - oh.serviceCharge)) AS netTotalSales,
#                 COUNT(DISTINCT oh.idtblorderHistory) AS TotalOrders
#             FROM tblorderhistory oh,
#             tblorder_detailshistory od
#             WHERE oh.Employee != ''
#                 AND od.order_ID = oh.idtblorderHistory
#                 AND oh.Outlet_Name = %s
#                 AND oh.Date BETWEEN %s AND %s
#                 AND oh.bill_no != ''
#             GROUP BY oh.Employee
#         """
#         cursor.execute(query, (outlet, dateStart, dateEnd))
#         rows = cursor.fetchall()

#         # Fetch void order counts per employee
#         void_query = """
#             SELECT 
#                 tt.Employee,
#                 COUNT(td.idtblorderTracker_Details) AS void_count
#             FROM tblorderTracker tt
#             , tblorderTracker_Details td 
#             WHERE 
#             tt.idtblorderTracker = td.orderTrackerID AND
#                 td.completedAt = 'VOID'
#                 AND tt.outlet_Name = %s
#                 AND tt.Date BETWEEN %s AND %s
#                 AND tt.Employee != ''
#             GROUP BY tt.Employee
#         """
#         cursor.execute(void_query, (outlet, dateStart, dateEnd))
#         void_rows = cursor.fetchall()

#         # Create a map of Employee -> Void count
#         void_map = {row["Employee"]: row["void_count"] for row in void_rows}

#         result = []
#         for row in rows:
#             # total_sales = row["Food_Sales"] + row["Beverage_Sales"] + row["Banquet_Sales"] - row["Discounts_Sales"]
#             # without_complimentary_total_sales = total_sales - row["Complimentary_Sales"]
#             dine_in = row["DineInSales"]
#             takeaway = row["TakeawaySales"]
#             banquet = row["BanquetSales"]
#             total_orders = row["TotalOrders"]
#             no_of_guests = row["noOfGuests"]
#             employee_name = row["Employee"]
#             total_sales = row["netTotalSales"]
#             result.append({
#                 "Employee": employee_name,
#                 "Total_Sales": float(row["netTotalSales"]),
#                 "Complimentary_Sales": float(row["Complimentary_Sales"]),
#                 "Banquet_Sales": float(row["Banquet_Sales"]),
#                 "Discounts_Sales": float(row["Discounts_Sales"]),
#                 "Food_Sales": float(row["Food_Sales"]),
#                 "Beverage_Sales": float(row["Beverage_Sales"]),
#                 "noOfGuests": int(no_of_guests),
#                 "DineInSales": float(dine_in),
#                 "TakeawaySales": float(takeaway),
#                 "BanquetSales": float(banquet),
#                 "DineInSalesPercent": round((dine_in / total_sales) * 100, 2) if total_sales else 0.0,
#                 "TakeawaySalesPercent": round((takeaway / total_sales) * 100, 2) if total_sales else 0.0,
#                 "BanquetSalesPercent": round((banquet / total_sales) * 100, 2) if total_sales else 0.0,
#                 "avgSales": round(total_sales / total_orders, 2) if total_orders else 0.0,
#                 "RevperGuest": round(total_sales / no_of_guests, 2) if no_of_guests else 0.0,
#                 "Void_Order_Count": void_map.get(employee_name, 0)
#             })

#         cursor.close()
#         mydb.close()
#         return jsonify(result)

#     except Exception as e:
#         return jsonify({"error": str(e)}), 400


from flask import Blueprint, jsonify, request
import mysql.connector
import os
from dotenv import load_dotenv
from flask_cors import cross_origin
from root.auth.check import token_auth

load_dotenv()

app_file104 = Blueprint('app_file104', __name__)

@app_file104.route("/employee-analytics", methods=["POST"])
@cross_origin()
def get_employee_sales():
    try:
        data = request.get_json()

        if not data or "token" not in data or not data["token"]:
            return jsonify({"error": "No token provided."}), 400

        token = data["token"]
        if not token_auth(token):
            return jsonify({"error": "Invalid token."}), 400

        dateStart = data.get("startDate")
        dateEnd = data.get("endDate")
        outlet = data.get("outlet")

        if not dateStart or not dateEnd or not outlet:
            return jsonify({"error": "Missing 'startDate', 'endDate' or 'outlet' in request body"}), 400

        mydb = mysql.connector.connect(
            host=os.getenv('host'),
            user=os.getenv('user'),
            password=os.getenv('password'),
            database=os.getenv('database')
        )
        cursor = mydb.cursor(dictionary=True)

        # Corrected query using subqueries to avoid duplication
        query = """
            SELECT 
                oh_data.Employee,
                oh_data.Complimentary_Sales,
                oh_data.Banquet_Sales,
                oh_data.Discounts_Sales,
                COALESCE(od_data.Food_Sales, 0) AS Food_Sales,
                COALESCE(od_data.Beverage_Sales, 0) AS Beverage_Sales,
                oh_data.noOfGuests,
                oh_data.DineInSales,
                oh_data.TakeawaySales,
                oh_data.BanquetSales,
                oh_data.netTotalSales,
                oh_data.TotalOrders
            FROM (
                SELECT 
                    Employee,
                    COALESCE(SUM(CASE WHEN PaymentMode IN ('Complimentary', 'Non Chargeable') THEN Total END), 0) AS Complimentary_Sales,
                    COALESCE(SUM(CASE WHEN Type = 'Banquet' THEN Total END), 0) AS Banquet_Sales,
                    COALESCE(SUM(CASE WHEN bill_no != '' THEN DiscountAmt END), 0) AS Discounts_Sales,
                    COALESCE(SUM(NoOfGuests), 0) AS noOfGuests,
                    COALESCE(SUM(CASE WHEN Type = 'Dine-In' AND bill_no != '' THEN (Total - VAT - serviceCharge) ELSE 0 END), 0) AS DineInSales,
                    COALESCE(SUM(CASE WHEN Type = 'Order' AND bill_no != '' THEN (Total - VAT - serviceCharge) ELSE 0 END), 0) AS TakeawaySales,
                    COALESCE(SUM(CASE WHEN Type = 'Banquet' AND bill_no != '' THEN (Total - VAT - serviceCharge) ELSE 0 END), 0) AS BanquetSales,
                    COALESCE(SUM(Total - VAT - serviceCharge), 0) AS netTotalSales,
                    COUNT(DISTINCT idtblorderHistory) AS TotalOrders
                FROM tblorderhistory
                WHERE Employee != ''
                    AND Outlet_Name = %s
                    AND Date BETWEEN %s AND %s
                    AND bill_no != ''
                GROUP BY Employee
            ) AS oh_data
            LEFT JOIN (
                SELECT 
                    oh.Employee,
                    COALESCE(SUM(CASE WHEN od.ItemType = 'Food' THEN od.Total END), 0) AS Food_Sales,
                    COALESCE(SUM(CASE WHEN od.ItemType = 'Beverage' THEN od.Total END), 0) AS Beverage_Sales
                FROM tblorderhistory oh
                JOIN tblorder_detailshistory od ON od.order_ID = oh.idtblorderHistory
                WHERE oh.Employee != ''
                    AND oh.Outlet_Name = %s
                    AND oh.Date BETWEEN %s AND %s
                    AND oh.bill_no != ''
                GROUP BY oh.Employee
            ) AS od_data
            ON oh_data.Employee = od_data.Employee
        """
        cursor.execute(query, (outlet, dateStart, dateEnd, outlet, dateStart, dateEnd))
        rows = cursor.fetchall()

        # Void order count
        void_query = """
            SELECT 
                tt.Employee,
                COUNT(td.idtblorderTracker_Details) AS void_count
            FROM tblorderTracker tt, tblorderTracker_Details td 
            WHERE tt.idtblorderTracker = td.orderTrackerID
                AND td.completedAt = 'VOID'
                AND tt.outlet_Name = %s
                AND tt.Date BETWEEN %s AND %s
                AND tt.Employee != ''
            GROUP BY tt.Employee
        """
        cursor.execute(void_query, (outlet, dateStart, dateEnd))
        void_rows = cursor.fetchall()
        void_map = {row["Employee"]: row["void_count"] for row in void_rows}

        result = []
        for row in rows:
            total_sales = row["netTotalSales"]
            dine_in = row["DineInSales"]
            takeaway = row["TakeawaySales"]
            banquet = row["BanquetSales"]
            no_of_guests = row["noOfGuests"]
            total_orders = row["TotalOrders"]
            employee_name = row["Employee"]

            result.append({
                "Employee": employee_name,
                "Total_Sales": total_sales,
                "Complimentary_Sales": float(row["Complimentary_Sales"]),
                "Banquet_Sales": float(row["Banquet_Sales"]),
                "Discounts_Sales": float(row["Discounts_Sales"]),
                "Food_Sales": float(row["Food_Sales"]),
                "Beverage_Sales": float(row["Beverage_Sales"]),
                "noOfGuests": int(no_of_guests),
                "DineInSales": float(dine_in),
                "TakeawaySales": float(takeaway),
                "BanquetSales": float(banquet),
                "DineInSalesPercent": round((dine_in / total_sales) * 100, 2) if total_sales else 0.0,
                "TakeawaySalesPercent": round((takeaway / total_sales) * 100, 2) if total_sales else 0.0,
                "BanquetSalesPercent": round((banquet / total_sales) * 100, 2) if total_sales else 0.0,
                "avgSales": round(total_sales / total_orders, 2) if total_orders else 0.0,
                "RevperGuest": round(total_sales / no_of_guests, 2) if no_of_guests else 0.0,
                "Void_Order_Count": void_map.get(employee_name, 0)
            })

        cursor.close()
        mydb.close()
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 400
