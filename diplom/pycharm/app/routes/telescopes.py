from flask import Blueprint, render_template, request, abort
from app.db import get_db
from sqlalchemy import text

telescopes_bp = Blueprint('telescopes', __name__)


@telescopes_bp.route('/')
def list_telescopes():
    """Список всех телескопов"""
    search_query = request.args.get('q', '').strip()

    with get_db() as conn:
        if search_query:
            telescopes = conn.execute(
                text("""
                    SELECT t.*, COUNT(ti.id) as images_count
                    FROM telescopes t
                    LEFT JOIN telescope_images ti ON t.id = ti.telescope_id
                    WHERE t.name ILIKE :search OR t.short_name ILIKE :search
                    GROUP BY t.id
                    ORDER BY t.launch_date DESC NULLS LAST
                """),
                {"search": f"%{search_query}%"}
            ).mappings().all()
        else:
            telescopes = conn.execute(
                text("""
                    SELECT t.*, COUNT(ti.id) as images_count
                    FROM telescopes t
                    LEFT JOIN telescope_images ti ON t.id = ti.telescope_id
                    GROUP BY t.id
                    ORDER BY t.launch_date DESC NULLS LAST
                """)
            ).mappings().all()

    return render_template('telescopes_list.html',
                           telescopes=telescopes,
                           search_query=search_query
                           )


@telescopes_bp.route('/<int:telescope_id>')
def show_telescope(telescope_id):
    """Детальная страница телескопа"""
    with get_db() as conn:
        telescope = conn.execute(
            text("""
                SELECT t.*, COUNT(ti.id) as images_count
                FROM telescopes t
                LEFT JOIN telescope_images ti ON t.id = ti.telescope_id
                WHERE t.id = :id
                GROUP BY t.id
            """),
            {"id": telescope_id}
        ).mappings().first()

        if not telescope:
            abort(404)

        # Получение изображения этого телескопа
        images = conn.execute(
            text("""
                SELECT id, title, description, image_url, release_date, wavelength
                FROM telescope_images
                WHERE telescope_id = :telescope_id
                ORDER BY release_date DESC
            """),
            {"telescope_id": telescope_id}
        ).mappings().all()

    return render_template('telescope_detail.html',
                           telescope=telescope,
                           images=images
                           )