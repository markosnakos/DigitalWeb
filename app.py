from flask import Flask, jsonify, request
from flask_pymongo import PyMongo
from flask_cors import CORS
from pymongo import TEXT
import numpy as np
from selenium import webdriver
from bson import ObjectId

app = Flask(__name__)
app.config["MONGO_URI"] = "mongodb://127.0.0.1:27017/pspi"
CORS(app)
mongo = PyMongo(app)
mongo.db.products.create_index([("name", TEXT)])


# Helper function to convert MongoDB ObjectId to string
def jsonify_product(product):
    product['_id'] = str(product['_id'])
    return product


# Helper function to calculate Levenshtein distance
def levenshtein_distance(s1, s2):
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


# Helper function to calculate similarity based on Levenshtein distance
def similarity(s1, s2):
    max_len = max(len(s1), len(s2))
    if max_len == 0:
        return 1.0
    return 1 - levenshtein_distance(s1, s2) / max_len


@app.route("/search", methods=["GET"])
def search():
    name = request.args.get("name", "")
    if not name:
        return jsonify({"error": "Search term is required"}), 400

    products = mongo.db.products.find()
    product_list = []
    for product in products:
        product_list.append(jsonify_product(product))

    # Filter products based on Levenshtein-based similarity
    threshold = 0.7
    filtered_products = []
    for product in product_list:
        sim = similarity(name, product['name'])
        if sim >= threshold:
            filtered_products.append(product)

    if filtered_products:
        return jsonify(filtered_products)
    else:
        return jsonify({"message": "Product not found"}), 404


@app.route("/add-product", methods=["POST"])
def add_product():
    product_data = request.json
    required_fields = ["name", "price", "production_year", "color", "size"]
    for field in required_fields:
        if field not in product_data or not product_data[field]:
            return jsonify({"error": f"{field} is required"}), 400

    valid_colors = ["1", "2", "3"]  # Adjust according to your needs
    valid_sizes = ["1", "2", "3", "4"]  # Adjust according to your needs

    if product_data["color"] not in valid_colors:
        return jsonify({"error": "Invalid color code"}), 400
    if product_data["size"] not in valid_sizes:
        return jsonify({"error": "Invalid size code"}), 400

    existing_product = mongo.db.products.find_one({"name": product_data["name"]})
    if existing_product:
        mongo.db.products.update_one(
            {"name": product_data["name"]},
            {"$set": {
                "price": product_data["price"],
                "production_year": product_data["production_year"],
                "color": product_data["color"],
                "size": product_data["size"]
            }}
        )
        return jsonify({"message": "Product updated successfully"})
    else:
        mongo.db.products.insert_one(product_data)
        return jsonify({"message": "Product added successfully"})


@app.route("/content-based-filtering", methods=["POST"])
def content_based_filtering():
    request_data = request.json
    try:
        input_product = np.array([
            int(request_data["production_year"]), float(request_data["price"]),
            int(request_data["color"]), int(request_data["size"])
        ])
    except KeyError as e:
        return jsonify({"error": f"Missing field {str(e)}"}), 400
    except ValueError:
        return jsonify({"error": "Invalid data type in input"}), 400

    similarity_threshold = 0.7
    similar_products = []

    for product in mongo.db.products.find():
        try:
            product_vector = np.array([int(product["production_year"]), float(product["price"]),
                                       int(product["color"]), int(product["size"])])
            dot_product = np.dot(input_product, product_vector)
            norm_input_product = np.linalg.norm(input_product)
            norm_product_vector = np.linalg.norm(product_vector)
            similarity = dot_product / (norm_input_product * norm_product_vector)

            if similarity > similarity_threshold:
                similar_products.append(product["name"])
        except KeyError:
            continue

    return jsonify(similar_products)


@app.route("/crawler", methods=["GET"])
def crawler():
    semester = request.args.get('semester', type=int)
    if not semester:
        return jsonify({"error": "Semester parameter is required"}), 400
    url = f"https://qa.auth.gr/el/x/studyguide/600000438/current?semester={semester}"

    options = webdriver.ChromeOptions()
    options.headless = True
    driver = webdriver.Chrome(options=options)

    driver.get(url)

    courses = driver.find_elements_by_css_selector(".table.table-hover.courses-table td.name")
    course_names = [course.text for course in courses]

    driver.quit()
    return jsonify(course_names)


if __name__ == "__main__":
    app.run(debug=True)