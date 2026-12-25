import os
from pymongo import MongoClient
from flask import Flask, jsonify, request

MONGO_URI = os.environ.get("MONGO_URI")
HOST = os.environ.get("HOST", "localhost")
PORT = os.environ.get("PORT", 5000)

client = MongoClient(MONGO_URI)
db = client["bookstore"]
books = db.books

app = Flask(__name__)

# READ
@app.route("/bookstore/books", methods=['GET'])
def get_books():
    return jsonify([book for book in books.find(
        {},
        {"_id": False}
    )])

@app.route("/bookstore/books/<isbn>", methods=['GET'])
def get_book_byisbn(isbn):
    book = books.find_one({"isbn": isbn}, {"_id": False})

    if book is None:
        return {"message": "Book not found"}, 404
    return jsonify(book), 200


# CREATE
@app.route("/bookstore/books", methods=['POST'])
def add_book():
    new_data = request.get_json()
    if books.find_one({"isbn": new_data["isbn"]}):
        return {"message": "Book already exists"}, 409
    
    result = books.insert_one(new_data)

    return jsonify({
        "message": "Book added successfully",
        "id": str(result.inserted_id)
    }), 201


# UPDATE
@app.route("/bookstore/books/<isbn>", methods=['PUT'])
def update_book(isbn):
    data = request.get_json()

    result = books.update_one(
        {"isbn": isbn},
        {
            "$set": {
                "price": data["price"]
            }
        }
    )
    if result.matched_count == 0:
        return {"message": "Book not found"}, 404
    return {"message": "Book updated successfully"}, 200


# DELETE
@app.route("/bookstore/books/<isbn>", methods=['DELETE'])
def delete_book(isbn):
    result = books.delete_one({"isbn": isbn})

    if result.deleted_count == 0:
        return {"message": "Book not found"}, 404
    return {"message": "Book deleted successfully"}, 200


if __name__ == "__main__":
    app.run(host=HOST, port=PORT)