from decimal import Decimal

from marshmallow import EXCLUDE, Schema, fields, validate


class UserCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )


class CategoryCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )
    # Якщо не передано або null — створюється глобальна категорія
    user_id = fields.Int(allow_none=True, load_default=None)


class RecordCreateSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    user_id = fields.Int(required=True, strict=True)
    category_id = fields.Int(required=True, strict=True)
    amount = fields.Decimal(
        required=True,
        as_string=False,
        places=2,
        validate=validate.Range(min=Decimal("0.01")),
    )