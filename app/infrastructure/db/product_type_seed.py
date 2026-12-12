
from app.core.database import SessionLocal
from app.infrastructure.models.product_type_model import ProductTypeModel


PRODUCT_TYPES = [
    {
        "code": "simple",
        "name": "Simple",
        "description": "Producto con un precio de venta propio."
    },
    {
        "code": "variants",
        "name": "Con variantes",
        "description": "Producto con diferentes presentaciones y precios."
    },
    {
        "code": "composite",
        "name": "Compuesto",
        "description": "Producto formado por una combinación de elementos."
    }
]


def seed_product_types():

    db = SessionLocal()

    try:
        for data in PRODUCT_TYPES:

            product_type = (
                db.query(ProductTypeModel)
                .filter(
                    ProductTypeModel.code == data["code"]
                )
                .first()
            )

            if product_type:
                product_type.is_deleted = False
                product_type.name = data["name"]
                product_type.description = data["description"]

            else:
                product_type = ProductTypeModel(
                    code=data["code"],
                    name=data["name"],
                    description=data["description"]
                )

                db.add(product_type)

        db.commit()

        print("Seed de tipos de productos ejecutado correctamente.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
