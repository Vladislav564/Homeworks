from flask import Blueprint, render_template, request, abort
from app.db import get_db
from sqlalchemy import text

objects_bp = Blueprint('objects', __name__)


@objects_bp.route('/')
def list_objects():
    """Список объектов космоса с изображениями от телескопов"""
    search_query = request.args.get('q', '').strip()

    with get_db() as conn:
        if search_query:
            objects = conn.execute(
                text("""
                    SELECT co.id, co.name, co.type, co.constellation, co.distance_light_years,
                           co.image_url, co.description, 
                           t.name as telescope_name, t.short_name as telescope_short_name,
                           ti.title as image_title
                    FROM celestial_objects co
                    LEFT JOIN telescope_images ti ON co.id = ti.celestial_object_id
                    LEFT JOIN telescopes t ON ti.telescope_id = t.id
                    WHERE co.name ILIKE :search 
                       OR co.type ILIKE :search
                       OR co.constellation ILIKE :search
                    GROUP BY co.id, t.name, t.short_name, ti.title
                    ORDER BY co.name
                """),
                {"search": f"%{search_query}%"}
            ).mappings().all()
        else:
            objects = conn.execute(
                text("""
                    SELECT co.id, co.name, co.type, co.constellation, co.distance_light_years,
                           co.image_url, co.description,
                           t.name as telescope_name, t.short_name as telescope_short_name,
                           ti.title as image_title
                    FROM celestial_objects co
                    LEFT JOIN telescope_images ti ON co.id = ti.celestial_object_id
                    LEFT JOIN telescopes t ON ti.telescope_id = t.id
                    GROUP BY co.id, t.name, t.short_name, ti.title
                    ORDER BY co.name
                """)
            ).mappings().all()

    return render_template('objects_list.html',
                           objects=objects,
                           search_query=search_query
                           )


@objects_bp.route('/<int:object_id>')
def show_object(object_id):
    """Детальная страница объекта космоса"""
    with get_db() as conn:
        obj = conn.execute(
            text("""
                SELECT co.*, 
                       t.id as telescope_id, t.name as telescope_name, t.short_name as telescope_short_name,
                       ti.id as image_id, ti.title as image_title
                FROM celestial_objects co
                LEFT JOIN telescope_images ti ON co.id = ti.celestial_object_id
                LEFT JOIN telescopes t ON ti.telescope_id = t.id
                WHERE co.id = :id
            """),
            {"id": object_id}
        ).mappings().first()

        if not obj:
            abort(404)

    return render_template('object_detail.html', object=obj)