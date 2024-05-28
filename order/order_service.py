# order_service.py
from flask import Flask, jsonify, render_template_string
import socket
import setproctitle

# Setzen des Prozessnamens
setproctitle.setproctitle("order")

app = Flask(__name__)

orders = [
    {"id": 1, "product_id": 1, "product": "Land Rover Range Rover", "quantity": 1, "customer_id": 1, "customer_name": "John Doe"},
    {"id": 2, "product_id": 4, "product": "BMW 3er", "quantity": 2, "customer_id": 2, "customer_name": "Jane Smith"},
    {"id": 3, "product_id": 8, "product": "Audi Q5", "quantity": 1, "customer_id": 3, "customer_name": "Bob Johnson"},
    {"id": 4, "product_id": 16, "product": "Tesla Model 3", "quantity": 3, "customer_id": 1, "customer_name": "John Doe"},
    {"id": 5, "product_id": 19, "product": "Ford Mustang", "quantity": 1, "customer_id": 2, "customer_name": "Jane Smith"},
    {"id": 6, "product_id": 22, "product": "Volkswagen Golf", "quantity": 2, "customer_id": 3, "customer_name": "Bob Johnson"},
    {"id": 7, "product_id": 10, "product": "Mercedes-Benz C-Klasse", "quantity": 1, "customer_id": 1, "customer_name": "John Doe"}
]

@app.route('/order/api', methods=['GET'])
def get_orders():
    return jsonify(orders)

@app.route('/order/api/<int:id>')
def get_order_by_id(id):
    order = next((o for o in orders if o['id'] == id), None)
    if order:
        return jsonify(order)
    else:
        return jsonify({"error": "Order not found"}), 404

@app.route('/order', methods=['GET'])
def get_orders_html():
    hostname = socket.gethostname()
    return f'''
    <html>
    <head>
        <title>Order Service on {hostname}</title>
        <link href="https://stackpath.bootstrapcdn.com/bootstrap/4.3.1/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body>
        <div class="container">
            <h1 class="mt-4">Order Service on {hostname}</h1>
            <p class="lead">List of orders</p>
            <ul class="list-group">
                {''.join([f'<li class="list-group-item">Order #{order["id"]}: {order["product"]} (Quantity: {order["quantity"]}, Customer: {order["customer_name"]}, Customer ID: {order["customer_id"]}, Product ID: {order["product_id"]})</li>' for order in orders])}
            </ul>
        </div>
    </body>
    </html>
    '''

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
