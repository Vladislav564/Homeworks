from flask import Blueprint, render_template, request, abort
from app.db import get_db
from sqlalchemy import text

scientists_bp = Blueprint('scientists', __name__)


@scientists_bp.route('/')
def list_scientists():
    """Список всех учёных с поиском по имени, открытиям, миссиям"""
    search_query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 12

    with get_db() as conn:
        if search_query:
            # Расширенный поиск: по имени, открытиям, миссиям
            scientists = conn.execute(
                text("""
                    SELECT DISTINCT 
                        s.id, s.first_name, s.last_name, s.country, s.image_url,
                        s.birth_year,
                        COUNT(DISTINCT ds.discovery_id) as discoveries_count
                    FROM scientists s
                    LEFT JOIN discovery_scientists ds ON s.id = ds.scientists_id
                    LEFT JOIN discoveries d ON ds.discovery_id = d.id
                    LEFT JOIN missions m ON d.mission_id = m.id
                    WHERE 
                        s.first_name ILIKE :search 
                        OR s.last_name ILIKE :search
                        OR d.title ILIKE :search
                        OR m.name ILIKE :search
                    GROUP BY s.id
                    ORDER BY s.last_name
                    LIMIT :limit OFFSET :offset
                """),
                {"search": f"%{search_query}%", "limit": per_page, "offset": (page - 1) * per_page}
            ).mappings().all()

            total = conn.execute(
                text("""
                    SELECT COUNT(DISTINCT s.id) as count
                    FROM scientists s
                    LEFT JOIN discovery_scientists ds ON s.id = ds.scientists_id
                    LEFT JOIN discoveries d ON ds.discovery_id = d.id
                    LEFT JOIN missions m ON d.mission_id = m.id
                    WHERE 
                        s.first_name ILIKE :search 
                        OR s.last_name ILIKE :search
                        OR d.title ILIKE :search
                        OR m.name ILIKE :search
                """),
                {"search": f"%{search_query}%"}
            ).mappings().first()['count']
        else:
            scientists = conn.execute(
                text("""
                    SELECT 
                        s.id, s.first_name, s.last_name, s.country, s.image_url,
                        s.birth_year,
                        COUNT(ds.discovery_id) as discoveries_count
                    FROM scientists s
                    LEFT JOIN discovery_scientists ds ON s.id = ds.scientists_id
                    GROUP BY s.id
                    ORDER BY s.last_name
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": per_page, "offset": (page - 1) * per_page}
            ).mappings().all()

            total = conn.execute(
                text("SELECT COUNT(*) as count FROM scientists")
            ).mappings().first()['count']

    return render_template('scientists_list.html',
                           scientists=scientists,
                           search_query=search_query,
                           page=page,
                           total=total,
                           per_page=per_page
                           )


@scientists_bp.route('/<int:scientist_id>')
def show_scientist(scientist_id):
    """Детальная страница учёного"""
    with get_db() as conn:
        # Получение информации об учёном
        scientist = conn.execute(
            text("""
                SELECT s.*, COUNT(ds.discovery_id) as discoveries_count
                FROM scientists s
                LEFT JOIN discovery_scientists ds ON s.id = ds.scientists_id
                WHERE s.id = :id
                GROUP BY s.id
            """),
            {"id": scientist_id}
        ).mappings().first()

        if not scientist:
            abort(404)

        # Открытия, связанные с учёным
        discoveries = conn.execute(
            text("""
                SELECT d.id, d.title, d.slug, d.summary, d.image_url, d.discovery_date,
                       c.name as category_name, c.color_code,
                       ds.role
                FROM discoveries d
                JOIN discovery_scientists ds ON d.id = ds.discovery_id
                LEFT JOIN categories c ON d.category_id = c.id
                WHERE ds.scientists_id = :scientists_id
                ORDER BY d.discovery_date DESC
            """),
            {"scientists_id": scientist_id}
        ).mappings().all()

        # Миссии, в которых участвовал учёный (через открытия)
        missions = conn.execute(
            text("""
                SELECT DISTINCT m.id, m.name, m.short_name, m.launch_date, m.image_url
                FROM missions m
                JOIN discoveries d ON d.mission_id = m.id
                JOIN discovery_scientists ds ON d.id = ds.discovery_id
                WHERE ds.scientists_id = :scientists_id
                ORDER BY m.launch_date DESC
            """),
            {"scientists_id": scientist_id}
        ).mappings().all()

    return render_template('scientist_detail.html',
                           scientist=scientist,
                           discoveries=discoveries,
                           missions=missions
                           )