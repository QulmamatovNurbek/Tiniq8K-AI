"""
errors.py — Custom HTTP error handlers (all messages in Uzbek).
"""

from flask import Flask, render_template


def register_error_handlers(app: Flask) -> None:

    @app.errorhandler(400)
    def bad_request(e):
        return render_template(
            "error.html",
            code=400,
            message="Noto'g'ri so'rov. Iltimos, ma'lumotlarni tekshiring.",
        ), 400

    @app.errorhandler(404)
    def not_found(e):
        return render_template(
            "error.html",
            code=404,
            message="Sahifa topilmadi. Bosh sahifaga qayting.",
        ), 404

    @app.errorhandler(413)
    def request_entity_too_large(e):
        return render_template(
            "error.html",
            code=413,
            message="Fayl hajmi juda katta. Maksimal ruxsat etilgan: 50 MB.",
        ), 413

    @app.errorhandler(500)
    def internal_error(e):
        return render_template(
            "error.html",
            code=500,
            message="Server ichki xatosi yuz berdi. Iltimos, qaytadan urinib ko'ring.",
        ), 500

    @app.errorhandler(503)
    def service_unavailable(e):
        return render_template(
            "error.html",
            code=503,
            message="Xizmat vaqtincha mavjud emas. Bir oz kutib, qaytadan urinib ko'ring.",
        ), 503
