from decimal import Decimal

from flask import Blueprint, jsonify, request
from marshmallow import ValidationError
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from .models import AccountModel, CategoryModel, RecordModel, UserModel, db
from .schemas import CategoryCreateSchema, RecordCreateSchema, UserCreateSchema

api_bp = Blueprint("api", __name__)

user_create_schema = UserCreateSchema()
category_create_schema = CategoryCreateSchema()
record_create_schema = RecordCreateSchema()


def serialize_user(user: UserModel) -> dict:
    account = user.accounts[0] if user.accounts else None
    return {
        "id": user.id,
        "name": user.name,
        "balance": float(account.balance) if account else 0.0,
    }


def serialize_category(category: CategoryModel) -> dict:
    return {
        "id": category.id,
        "name": category.name,
        "user_id": category.user_id,
        "scope": "global" if category.user_id is None else "personal",
    }


def serialize_record(record: RecordModel) -> dict:
    return {
        "id": record.id,
        "user_id": record.user_id,
        "category_id": record.category_id,
        "created_at": record.created_at.isoformat(),
        "amount": float(record.amount),
    }


# ==================== USERS ====================

@api_bp.route("/users", methods=["GET"])
def get_users():
    users = UserModel.query.order_by(UserModel.id).all()
    return jsonify([serialize_user(u) for u in users]), 200


@api_bp.route("/user/<int:user_id>", methods=["GET"])
def get_user(user_id: int):
    user = db.session.get(UserModel, user_id)
    if not user:
        return jsonify({"error": "not_found", "message": f"User with id {user_id} not found"}), 404
    return jsonify(serialize_user(user)), 200


@api_bp.route("/user", methods=["POST"])
def create_user():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "invalid_request", "message": "Request body must be a JSON object"}), 400

    try:
        data = user_create_schema.load(payload)
    except ValidationError as err:
        return jsonify({"error": "validation_error", "errors": err.messages}), 400

    clean_name = data["name"].strip()
    if not clean_name:
        return jsonify({"error": "validation_error", "errors": {"name": ["Field cannot be blank"]}}), 400

    user = UserModel(name=clean_name)
    account = AccountModel(user=user, balance=Decimal("1000.00"))
    db.session.add(user)
    db.session.add(account)
    db.session.commit()

    return jsonify(serialize_user(user)), 201


@api_bp.route("/user/<int:user_id>", methods=["DELETE"])
def delete_user(user_id: int):
    user = db.session.get(UserModel, user_id)
    if not user:
        return jsonify({"error": "not_found", "message": f"User with id {user_id} not found"}), 404

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": f"User {user_id} deleted"}), 200


# ==================== CATEGORIES ====================

@api_bp.route("/category", methods=["GET"])
def get_categories():
    user_id_raw = request.args.get("user_id")

    if user_id_raw is not None:
        try:
            user_id = int(user_id_raw)
        except ValueError:
            return jsonify({
                "error": "invalid_request",
                "message": "Query parameter 'user_id' must be an integer",
            }), 400

        categories = CategoryModel.query.filter(
            or_(CategoryModel.user_id.is_(None), CategoryModel.user_id == user_id)
        ).order_by(CategoryModel.id).all()
    else:
        categories = CategoryModel.query.filter(
            CategoryModel.user_id.is_(None)
        ).order_by(CategoryModel.id).all()

    return jsonify([serialize_category(c) for c in categories]), 200


@api_bp.route("/category", methods=["POST"])
def create_category():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "invalid_request", "message": "Request body must be a JSON object"}), 400

    try:
        data = category_create_schema.load(payload)
    except ValidationError as err:
        return jsonify({"error": "validation_error", "errors": err.messages}), 400

    clean_name = data["name"].strip()
    if not clean_name:
        return jsonify({"error": "validation_error", "errors": {"name": ["Field cannot be blank"]}}), 400

    owner_id = data.get("user_id")
    if owner_id is not None:
        owner = db.session.get(UserModel, owner_id)
        if not owner:
            return jsonify({
                "error": "not_found",
                "message": f"User with id {owner_id} does not exist for personal category",
            }), 404

    category = CategoryModel(name=clean_name, user_id=owner_id)
    db.session.add(category)
    db.session.commit()

    return jsonify(serialize_category(category)), 201


@api_bp.route("/category/<int:category_id>", methods=["DELETE"])
def delete_category(category_id: int):
    category = db.session.get(CategoryModel, category_id)
    if not category:
        return jsonify({"error": "not_found", "message": f"Category with id {category_id} not found"}), 404

    try:
        db.session.delete(category)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "conflict",
            "message": "Cannot delete category referenced by existing records",
        }), 409

    return jsonify({"message": f"Category {category_id} deleted"}), 200


# ==================== RECORDS ====================

@api_bp.route("/record", methods=["POST"])
def create_record():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "invalid_request", "message": "Request body must be a JSON object"}), 400

    try:
        data = record_create_schema.load(payload)
    except ValidationError as err:
        return jsonify({"error": "validation_error", "errors": err.messages}), 400

    user_id = data["user_id"]
    category_id = data["category_id"]
    amount = Decimal(str(data["amount"]))

    user = db.session.get(UserModel, user_id)
    if not user:
        return jsonify({"error": "not_found", "message": f"User with id {user_id} does not exist"}), 404

    category = db.session.get(CategoryModel, category_id)
    if not category:
        return jsonify({"error": "not_found", "message": f"Category with id {category_id} does not exist"}), 404

    # Перевірка прав доступу до категорії: глобальна (user_id is None) або власна категорія користувача
    if category.user_id is not None and category.user_id != user_id:
        return jsonify({
            "error": "forbidden",
            "message": "Personal category belongs to another user and cannot be selected",
        }), 403

    account = AccountModel.query.filter_by(user_id=user_id).first()
    if account is None or account.balance < amount:
        return jsonify({
            "error": "insufficient_funds",
            "message": "Insufficient account balance",
        }), 400

    account.balance = account.balance - amount
    record = RecordModel(
        user_id=user_id,
        category_id=category_id,
        amount=amount,
    )
    db.session.add(record)
    db.session.commit()

    return jsonify({
        "record": serialize_record(record),
        "remaining_balance": float(account.balance),
    }), 201


@api_bp.route("/record/<int:record_id>", methods=["GET"])
def get_record(record_id: int):
    record = db.session.get(RecordModel, record_id)
    if not record:
        return jsonify({"error": "not_found", "message": f"Record with id {record_id} not found"}), 404
    return jsonify(serialize_record(record)), 200


@api_bp.route("/record/<int:record_id>", methods=["DELETE"])
def delete_record(record_id: int):
    record = db.session.get(RecordModel, record_id)
    if not record:
        return jsonify({"error": "not_found", "message": f"Record with id {record_id} not found"}), 404

    db.session.delete(record)
    db.session.commit()
    return jsonify({"message": f"Record {record_id} deleted"}), 200


@api_bp.route("/record", methods=["GET"])
def filter_records():
    user_id_param = request.args.get("user_id")
    category_id_param = request.args.get("category_id")

    if user_id_param is None and category_id_param is None:
        return jsonify({
            "error": "invalid_request",
            "message": "At least one query parameter ('user_id' or 'category_id') is required for filtration",
        }), 400

    query = RecordModel.query

    if user_id_param is not None:
        try:
            user_id = int(user_id_param)
        except ValueError:
            return jsonify({
                "error": "invalid_request",
                "message": "Query parameter 'user_id' must be an integer",
            }), 400
        query = query.filter(RecordModel.user_id == user_id)

    if category_id_param is not None:
        try:
            category_id = int(category_id_param)
        except ValueError:
            return jsonify({
                "error": "invalid_request",
                "message": "Query parameter 'category_id' must be an integer",
            }), 400
        query = query.filter(RecordModel.category_id == category_id)

    records = query.order_by(RecordModel.id).all()
    return jsonify([serialize_record(r) for r in records]), 200