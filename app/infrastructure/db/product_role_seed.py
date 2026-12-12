
from app.core.database import SessionLocal
from app.infrastructure.models.product_role_model import ProductRoleModel


def seed_product_roles() -> None:

    roles = [
        {
            "code": "MENU_MAIN",
            "name": "Plato principal",
            "description": "Producto que puede utilizarse como plato principal del menú diario."
        },
        {
            "code": "MENU_ENTRY",
            "name": "Entrada",
            "description": "Producto que puede utilizarse como entrada del menú diario."
        },
        {
            "code": "ADD_ON",
            "name": "Adicional",
            "description": "Producto que puede ofrecerse como adicional de otro producto."
        }
    ]

    db = SessionLocal()

    try:
        for role_data in roles:

            role = (
                db.query(ProductRoleModel)
                .filter(
                    ProductRoleModel.code == role_data["code"]
                )
                .first()
            )

            if not role:
                role = ProductRoleModel(**role_data)
                db.add(role)
                print(f"Rol {role_data['code']} creado")

            else:
                print(f"Rol {role_data['code']} ya existe")

        db.commit()
        print("Seed Product Roles completado")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_product_roles()
