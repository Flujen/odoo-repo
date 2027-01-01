{
    "name": "Library book",
    "summary": "Library book",
    "category": "Uncategorized",
    "version": "19.0.1.0.0",
    "author": "Flujen",
    "website": "https://github.com/Flujen",
    "license": "LGPL-3",
    "depends": [
        # Your own dependencies below
        "base",
        "server_environment",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/library_book_views.xml",
    ],
    "external_dependencies": {"python": ["phonenumbers"]},
    "installable": True,
}
