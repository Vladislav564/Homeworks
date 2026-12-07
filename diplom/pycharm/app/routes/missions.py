from flask import Blueprint, render_template, request, abort
from app.db import get_db
from sqlalchemy import text

missions_bp = Blueprint('missions', __name__)


@missions_bp.route('/')
def list_missions():
    """Список всех космических миссий"""
    search_query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 9

    with get_db() as conn:
        # Базовый запрос
        if search_query:
            missions = conn.execute(
                text("""
                    SELECT m.*, COUNT(d.id) as discoveries_count
                    FROM missions m
                    LEFT JOIN discoveries d ON d.mission_id = m.id
                    WHERE m.name ILIKE :search OR m.short_name ILIKE :search
                    GROUP BY m.id
                    ORDER BY m.launch_date DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"search": f"%{search_query}%", "limit": per_page, "offset": (page - 1) * per_page}
            ).mappings().all()

            total = conn.execute(
                text("""
                    SELECT COUNT(*) as count FROM missions
                    WHERE name ILIKE :search OR short_name ILIKE :search
                """),
                {"search": f"%{search_query}%"}
            ).mappings().first()['count']
        else:
            missions = conn.execute(
                text("""
                    SELECT m.*, COUNT(d.id) as discoveries_count
                    FROM missions m
                    LEFT JOIN discoveries d ON d.mission_id = m.id
                    GROUP BY m.id
                    ORDER BY m.launch_date DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": per_page, "offset": (page - 1) * per_page}
            ).mappings().all()

            total = conn.execute(
                text("SELECT COUNT(*) as count FROM missions")
            ).mappings().first()['count']

    return render_template('missions_list.html',
                           missions=missions,
                           search_query=search_query,
                           page=page,
                           total=total,
                           per_page=per_page
                           )


@missions_bp.route('/<int:mission_id>')
def show_mission(mission_id):
    """Детальная страница миссии"""
    with get_db() as conn:
        # Получение информации о миссии
        mission = conn.execute(
            text("""
                SELECT m.*, COUNT(d.id) as discoveries_count
                FROM missions m
                LEFT JOIN discoveries d ON d.mission_id = m.id
                WHERE m.id = :id
                GROUP BY m.id
            """),
            {"id": mission_id}
        ).mappings().first()

        if not mission:
            abort(404)

        # Получение открытий, связанных с этой миссией
        discoveries = conn.execute(
            text("""
                SELECT d.id, d.title, d.slug, d.summary, d.image_url, d.discovery_date,
                       c.name as category_name, c.color_code
                FROM discoveries d
                LEFT JOIN categories c ON d.category_id = c.id
                WHERE d.mission_id = :mission_id
                ORDER BY d.discovery_date DESC
                LIMIT 10
            """),
            {"mission_id": mission_id}
        ).mappings().all()

    return render_template('mission_detail.html',
                           mission=mission,
                           discoveries=discoveries
                           )