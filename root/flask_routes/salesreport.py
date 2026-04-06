# from flask import  Blueprint,request
# import mysql.connector
# from flask_cors import cross_origin
# import os
# from dotenv import load_dotenv
# load_dotenv()
# app_file7= Blueprint('app_file7',__name__)
# from root.auth.check import token_auth



# @app_file7.route("/saleshistory", methods=["POST"])
# @cross_origin()
# def stats():
#     try:
#         mydb = mysql.connector.connect(host=os.getenv('host'), user=os.getenv('user'), password=os.getenv('password'))
#         cursor = mydb.cursor(buffered=True)
#         database_sql = "USE {};".format(os.getenv('database'))
#         cursor.execute(database_sql)
#         json = request.get_json()
#         if "token" not in json  or not any([json["token"]])  or json["token"]=="":
#             data = {"error":"No token provided."}
#             return data,400
#         token = json["token"]
#         if not token_auth(token):
#             data = {"error":"Invalid token."}
#             return data,400
#         if "outlet" not in json or "dateStart" not in json or "dateEnd" not in json:
#             data = {"error":"Some fields are missing"}
#             return data,400
#         outlet = json["outlet"]
#         startDate = json["dateStart"]
#         endDate = json["dateEnd"]
#         orderHistory =f"""SELECT Date,bill_no,(Total-serviceCharge-VAT) as 'Subtotal', Outlet_OrderID as id,serviceCharge, VAT,  Total, DiscountAmt, PaymentMode, GuestName FROM `tblorderhistory` where Date BETWEEN %s and %s and Outlet_Name =%s and not bill_no='' ORDER BY CAST(bill_no AS UNSIGNED)"""
#         cursor.execute(orderHistory,(
#             startDate,endDate,outlet,
#         ),)
#         result = cursor.fetchall()
#         if result == []:
#             data = {"error":"No data available."}
#             return data,400
#         row_headers=[x[0] for x in cursor.description] 
#         json_data=[]
#         for res in result:
#             json_data.append(dict(zip(row_headers,res)))
#         statsSql =f"""SELECT SUM(DiscountAmt) AS DiscountAmountSum, SUM(Total-serviceCharge-VAT) AS SubtotalAmountSum, SUM(Total) AS TotalSum, SUM(VAT) AS VatSum, SUM(serviceCharge) as ServiceChargeSum,SUM(NoOfGuests) as TotalGuestsServed,COUNT(idtblorderHistory) AS TotalOrders, COUNT(DISTINCT Date) AS DaysOperated  FROM `tblorderhistory` where Date BETWEEN %s and %s and Outlet_Name =%s and not bill_no='' order by bill_no"""
#         cursor.execute(statsSql,(startDate,endDate,outlet,),)
#         statsResult = cursor.fetchall()
#         Stats_json_data=[]
#         if statsResult == []:
#             Stats_json_data[0]["orderDetails"]= {"error":"No data available."}
#         else:
#             row_headers=[x[0] for x in cursor.description] 
#             for res in statsResult:
#                 Stats_json_data.append(dict(zip(row_headers,res)))
#             Stats_json_data[0]["orderDetails"]= json_data
#         items_food_Sql =f"""SELECT a.Description, a.itemName, sum(a.count)  as quantity, a.itemRate as itemrate, sum(a.Total) as total,a.ItemType FROM tblorder_detailshistory a, tblorderhistory b WHERE  a.ItemType='Food'  and  a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!=''  group by a.ItemName,a.Description  order by a.Description, sum(a.count) DESC """
#         cursor.execute(items_food_Sql,(outlet,startDate,endDate,),)
#         items_foodResult = cursor.fetchall()
#         items_food_json_data=[]
#         # if items_foodResult == []:
#         #     items_food_json_data["Data"] = {"error":"No data available."}
#         row_headers=[x[0] for x in cursor.description] 
#         for res in items_foodResult:
#             items_food_json_data.append(dict(zip(row_headers,res)))

#         items_Other_Sql =f"""SELECT a.Description, a.itemName, sum(a.count)  as quantity, a.itemRate as itemrate, sum(a.Total) as total,a.ItemType FROM tblorder_detailshistory a, tblorderhistory b WHERE  a.ItemType='Other'  and  a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!=''  group by a.ItemName,a.Description  order by a.Description, sum(a.count) DESC """
#         cursor.execute(items_Other_Sql,(outlet,startDate,endDate,),)
#         items_OtherResult = cursor.fetchall()
#         items_Other_json_data=[]
#         # if items_OtherResult == []:
#         #     items_Other_json_data["Data"] = {"error":"No data available."}
#         row_headers=[x[0] for x in cursor.description] 
#         for res in items_OtherResult:
#             items_Other_json_data.append(dict(zip(row_headers,res)))

#         items_beverage_Sql =f"""SELECT a.Description, a.itemName, sum(a.count)  as quantity, a.itemRate as itemrate, sum(a.Total) as total,a.ItemType FROM tblorder_detailshistory a, tblorderhistory b WHERE  a.ItemType!='Food'  and  a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!=''  group by a.ItemName,a.Description  order by a.Description, sum(a.count) DESC"""
#         cursor.execute(items_beverage_Sql,(outlet,startDate,endDate,),)
#         items_beverageResult = cursor.fetchall()
#         if items_beverageResult == []:
#             items_beverage_json_data= {"error":"No data available."}
#         else:
#             row_headers=[x[0] for x in cursor.description] 
#             items_beverage_json_data=[]
#             for res in items_beverageResult:
#                 items_beverage_json_data.append(dict(zip(row_headers,res)))
#         items_sum_Sql =f"""SELECT (SELECT sum(a.total) as quantity FROM tblorder_detailshistory a, tblorderhistory b WHERE a.ItemType!='Food'  and a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!='') as beveragetotal, 
#                         (SELECT sum( a.count) FROM tblorder_detailshistory a, tblorderhistory b WHERE a.ItemType!='Food'  and a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!='')as beveragequantity , 
#                         (SELECT sum(a.total) as quantity FROM tblorder_detailshistory a, tblorderhistory b WHERE a.ItemType='Food'  and a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!='') as foodtotal, 
#                         (SELECT sum( a.count) FROM tblorder_detailshistory a, tblorderhistory b WHERE a.ItemType='Food'  and a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!='')as foodquantity,
#                         (SELECT sum(a.total) as quantity FROM tblorder_detailshistory a, tblorderhistory b WHERE a.ItemType='Other'  and a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!='') as Othertotal, 
#                         (SELECT sum( a.count) FROM tblorder_detailshistory a, tblorderhistory b WHERE a.ItemType='Other'  and a.order_ID = b.idtblorderHistory and b.Outlet_Name =%s and b.Date BETWEEN %s and %s and b.bill_no!='')as Otherquantity"""
#         cursor.execute(items_sum_Sql,(outlet,startDate,endDate,outlet,startDate,endDate,outlet,startDate,endDate,outlet,startDate,endDate,outlet,startDate,endDate,outlet,startDate,endDate,),)
#         items_sumResult = cursor.fetchall()
#         if items_sumResult == []:
#             items_sum_json_data = {"error":"No data available."}
#         else:
#             items_sum_json_data=[]
#             row_headers=[x[0] for x in cursor.description] 
#             for res in items_sumResult:
#                 items_sum_json_data.append(dict(zip(row_headers,res)))
#         beverageGrouptotalSql= f"""SELECT sum(a.Total) as groupTotal, a.Description as groupName FROM tblorder_detailshistory a, tblorderhistory b WHERE  b.Outlet_Name =%s and b.Date BETWEEN %s and %s and a.ItemType!='Food'  and  a.order_ID = b.idtblorderHistory and b.bill_no!=''  group by a.Description ORDER BY sum(a.Total)  DESC"""
#         cursor.execute(beverageGrouptotalSql,(outlet,startDate,endDate,),)
#         beverageGroupResult = cursor.fetchall()        
#         if beverageGroupResult == []:
#             beverageGroup_json_data = {"error":"No data available."}
#         else:
#             beverageGroup_json_data=[]
#             row_headers=[x[0] for x in cursor.description] 
#             for res in beverageGroupResult:
#                 beverageGroup_json_data.append(dict(zip(row_headers,res)))
#         foodGrouptotalSql= f"""SELECT sum(a.Total) as groupTotal, a.Description as groupName FROM tblorder_detailshistory a, tblorderhistory b WHERE   b.Outlet_Name =%s and b.Date BETWEEN %s and %s and a.ItemType='Food'  and  a.order_ID = b.idtblorderHistory and b.bill_no!=''  group by a.Description ORDER BY sum(a.Total)  DESC"""
#         cursor.execute(foodGrouptotalSql,(outlet,startDate,endDate,),)
#         foodGroupResult = cursor.fetchall()        
#         if foodGroupResult == []:
#             foodGroup_json_data = {"error":"No data available."}
#         else:
#             foodGroup_json_data=[]
#             row_headers=[x[0] for x in cursor.description] 
#             for res in foodGroupResult:
#                 foodGroup_json_data.append(dict(zip(row_headers,res)))
#         OtherGrouptotalSql= f"""SELECT sum(a.Total) as groupTotal, a.Description as groupName FROM tblorder_detailshistory a, tblorderhistory b WHERE   b.Outlet_Name =%s and b.Date BETWEEN %s and %s and a.ItemType='Other'  and  a.order_ID = b.idtblorderHistory and b.bill_no!=''  group by a.Description ORDER BY sum(a.Total)  DESC"""
#         cursor.execute(OtherGrouptotalSql,(outlet,startDate,endDate,),)
#         OtherGroupResult = cursor.fetchall()        
#         if OtherGroupResult == []:
#             OtherGroup_json_data = {"error":"No data available."}
#         else:
#             OtherGroup_json_data=[]
#             row_headers=[x[0] for x in cursor.description] 
#             for res in OtherGroupResult:
#                 OtherGroup_json_data.append(dict(zip(row_headers,res)))
#         itemsumDetailsJson={"itemSum":items_sum_json_data,"food":items_food_json_data,"foodGroup":foodGroup_json_data,"beverage":items_beverage_json_data,"beverageGroup":beverageGroup_json_data, "otherGroup": OtherGroup_json_data, "other":items_Other_json_data}
#         Stats_json_data[0]["itemDetails"]= itemsumDetailsJson
#         mydb.close()
#         return Stats_json_data[0]
#     except Exception as error:
#         data ={'error':str(error)}
#         return data,400

from flask import Blueprint, request
import mysql.connector
from flask_cors import cross_origin
import os
from dotenv import load_dotenv
from root.auth.check import token_auth

load_dotenv()
app_file7 = Blueprint('app_file7', __name__)

@app_file7.route("/saleshistory", methods=["POST"])
@cross_origin()
def stats():
    try:
        mydb = mysql.connector.connect(
            host=os.getenv('host'),
            user=os.getenv('user'),
            password=os.getenv('password'),
            database=os.getenv('database')
        )
        cursor = mydb.cursor()
        json = request.get_json()

        if "token" not in json or not json["token"]:
            return {"error": "No token provided."}, 400

        token = json["token"]
        if not token_auth(token):
            return {"error": "Invalid token."}, 400

        if not all(k in json for k in ("outlet", "dateStart", "dateEnd")):
            return {"error": "Some fields are missing"}, 400

        outlet = json["outlet"]
        startDate = json["dateStart"]
        endDate = json["dateEnd"]

        # Order summary
        cursor.execute("""
            SELECT Date, bill_no, (Total - serviceCharge - VAT) as Subtotal,
                   Outlet_OrderID as id, serviceCharge, VAT, Total,
                   DiscountAmt, PaymentMode, GuestName
            FROM tblorderhistory
            WHERE Date BETWEEN %s AND %s AND Outlet_Name = %s AND bill_no != ''
            ORDER BY CAST(bill_no AS UNSIGNED)
        """, (startDate, endDate, outlet))

        row_headers = [x[0] for x in cursor.description]
        json_data = [dict(zip(row_headers, row)) for row in cursor.fetchall()]

        # Overall stats
        cursor.execute("""
            SELECT SUM(DiscountAmt) AS DiscountAmountSum,
                   SUM(Total - serviceCharge - VAT) AS SubtotalAmountSum,
                   SUM(Total) AS TotalSum, SUM(VAT) AS VatSum,
                   SUM(serviceCharge) AS ServiceChargeSum,
                   SUM(NoOfGuests) AS TotalGuestsServed,
                   COUNT(idtblorderHistory) AS TotalOrders,
                   COUNT(DISTINCT Date) AS DaysOperated
            FROM tblorderhistory
            WHERE Date BETWEEN %s AND %s AND Outlet_Name = %s AND bill_no != ''
        """, (startDate, endDate, outlet))

        row_headers = [x[0] for x in cursor.description]
        stats_data = [dict(zip(row_headers, row)) for row in cursor.fetchall()]
        stats_data[0]["orderDetails"] = json_data

        # Typewise item queries
        def fetch_items(item_type):
            cursor.execute(f"""
                SELECT a.Description, a.itemName, a.itemRate as itemrate, a.ItemType,
                       SUM(a.count) AS quantity, SUM(a.Total) AS total
                FROM tblorder_detailshistory a
                JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory
                WHERE a.ItemType = %s AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != ''
                GROUP BY a.Description, a.itemName, a.itemRate, a.ItemType
                ORDER BY a.Description, quantity DESC
            """, (item_type, outlet, startDate, endDate))
            return [dict(zip([x[0] for x in cursor.description], row)) for row in cursor.fetchall()]

        def fetch_group_totals(item_type):
            cursor.execute("""
                SELECT SUM(a.Total) AS groupTotal, a.Description AS groupName
                FROM tblorder_detailshistory a
                JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory
                WHERE a.ItemType = %s AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != ''
                GROUP BY a.Description
                ORDER BY groupTotal DESC
            """, (item_type, outlet, startDate, endDate))
            return [dict(zip([x[0] for x in cursor.description], row)) for row in cursor.fetchall()]

        # Fetch and combine
        food_items = fetch_items("Food")
        beverage_items = fetch_items("Beverage")
        other_items = fetch_items("Other")

        food_group = fetch_group_totals("Food")
        beverage_group = fetch_group_totals("Beverage")
        other_group = fetch_group_totals("Other")

        # Summarized totals
        cursor.execute("""
            SELECT 
                (SELECT SUM(a.Total) FROM tblorder_detailshistory a JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory WHERE a.ItemType='Food' AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != '') AS foodtotal,
                (SELECT SUM(a.count) FROM tblorder_detailshistory a JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory WHERE a.ItemType='Food' AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != '') AS foodquantity,
                (SELECT SUM(a.Total) FROM tblorder_detailshistory a JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory WHERE a.ItemType='Beverage' AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != '') AS beveragetotal,
                (SELECT SUM(a.count) FROM tblorder_detailshistory a JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory WHERE a.ItemType='Beverage' AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != '') AS beveragequantity,
                (SELECT SUM(a.Total) FROM tblorder_detailshistory a JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory WHERE a.ItemType='Other' AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != '') AS Othertotal,
                (SELECT SUM(a.count) FROM tblorder_detailshistory a JOIN tblorderhistory b ON a.order_ID = b.idtblorderHistory WHERE a.ItemType='Other' AND b.Outlet_Name = %s AND b.Date BETWEEN %s AND %s AND b.bill_no != '') AS Otherquantity
        """, (outlet, startDate, endDate, outlet, startDate, endDate,
              outlet, startDate, endDate, outlet, startDate, endDate,
              outlet, startDate, endDate, outlet, startDate, endDate))

        row_headers = [x[0] for x in cursor.description]
        item_sum = [dict(zip(row_headers, row)) for row in cursor.fetchall()]

        stats_data[0]["itemDetails"] = {
            "itemSum": item_sum,
            "food": food_items,
            "foodGroup": food_group,
            "beverage": beverage_items,
            "beverageGroup": beverage_group,
            "other": other_items,
            "otherGroup": other_group
        }

        mydb.close()
        return stats_data[0]

    except Exception as error:
        return {"error": str(error)}, 400
