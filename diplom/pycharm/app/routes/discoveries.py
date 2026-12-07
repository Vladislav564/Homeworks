from flask import Blueprint, render_template, request, abort
from app.db import get_db
from sqlalchemy import text


discoveries_bp = Blueprint('discoveries', __name__)

@discoveries_bp.route('/')
def list_discoveries():
    category_slug = request.args.get('category', None)
    page = request.args.get('page', 1, type=int)
    per_page = 9

    with get_db() as conn:
        # Базовый запрос
        if category_slug:
            # Фильтр по категории
            discoveries = conn.execute(
                text("""
                    SELECT d.id, d.title, d.slug, d.summary, d.image_url, d.discovery_date,
                           c.name as category_name, c.color_code
                    FROM discoveries d
                    JOIN categories c ON d.category_id = c.id
                    WHERE c.slug = :slug
                    ORDER BY d.publication_date DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"slug": category_slug, "limit": per_page, "offset": (page - 1) * per_page}
            ).mappings().all()


            # Получение текущей категории для заголовка
            current_category = conn.execute(
                text("SELECT name, description FROM categories WHERE slug = :slug"),
                {"slug": category_slug}
            ).mappings().first()
        else:
            # Все открытия
            discoveries = conn.execute(
                text("""
                    SELECT d.id, d.title, d.summary, d.image_url, d.discovery_date,
                           c.name as category_name, c.color_code
                    FROM discoveries d
                    LEFT JOIN categories c ON d.category_id = c.id
                    ORDER BY d.publication_date DESC
                    LIMIT :limit OFFSET :offset
                """),
                {"limit": per_page, "offset": (page - 1) * per_page}
            ).mappings().all()
            current_category = None

        # Все категории для фильтра вверху страницы
        all_categories = conn.execute(
            text("SELECT id, name FROM categories ORDER BY name")
        ).mappings().all()

    return render_template('discoveries_list.html',
                           discoveries=discoveries,
                           current_category=current_category,
                           all_categories=all_categories,
                           page=page
                           )


@discoveries_bp.route('/<int:discovery_id>')
def show_discovery(discovery_id):
    """Детальная страница отдельного открытия"""
    with get_db() as conn:
        # 1. Получение основной информации об открытии
        discovery = conn.execute(
            text("""
                SELECT d.*, c.name as category_name, c.color_code, m.name as mission_name, m.id as mission_id, t.id as telescope_id
                FROM discoveries d
                LEFT JOIN categories c ON d.category_id = c.id
                LEFT JOIN missions m ON d.mission_id = m.id
                LEFT JOIN telescopes t ON d.telescope_id = t.id
                WHERE d.id = :id
            """),
            {"id": discovery_id}
        ).mappings().first()

        if not discovery:
            abort(404)


        # Получение учёных, связанных с открытием
        scientists = conn.execute(
            text("""
                SELECT s.id, s.first_name, s.last_name, s.country, s.image_url, ds.role
                FROM scientists s
                JOIN discovery_scientists ds ON s.id = ds.scientists_id
                WHERE ds.discovery_id = :id
                ORDER BY ds.role DESC, s.last_name
            """),
            {"id": discovery_id}
        ).mappings().all()

        #  Получение детальной информации о миссии (если есть)
        mission = None
        if discovery['mission_id']:
            mission = conn.execute(
                text("""
                    SELECT id, name, description, launch_date, agency
                    FROM missions
                    WHERE id = :id
                """),
                {"id": discovery['mission_id']}
            ).mappings().first()

        telescope = None
        if discovery['telescope_id']:
            telescope = conn.execute(
                text("""
                SELECT id, name, short_name, description, launch_date, agency 
                FROM telescopes
                where id = :id
                """),
                {"id": discovery['telescope_id']}
            ).mappings().first()

        #  Предыдущее и следующее открытие (для навигации)
        prev_discovery = conn.execute(
            text("""
                SELECT id, title FROM discoveries
                WHERE discovery_date < :date OR (discovery_date = :date AND id < :id)
                ORDER BY discovery_date DESC, id DESC
                LIMIT 1
            """),
            {"date": discovery['discovery_date'], "id": discovery_id}
        ).mappings().first()

        next_discovery = conn.execute(
            text("""
                SELECT id, title FROM discoveries
                WHERE discovery_date > :date OR (discovery_date = :date AND id > :id)
                ORDER BY discovery_date ASC, id ASC
                LIMIT 1
            """),
            {"date": discovery['discovery_date'], "id": discovery_id}
        ).mappings().first()

    return render_template('discovery_detail.html',
                           discovery=discovery,
                           scientists=scientists,
                           mission=mission,
                           telescope=telescope,
                           prev_discovery=prev_discovery,
                           next_discovery=next_discovery
                           )


@discoveries_bp.route('/slug/<slug>')
def show_discovery_by_slug(slug):
    """Перенаправление с slug на ID"""
    with get_db() as conn:
        discovery_id = conn.execute(
            text("SELECT id FROM discoveries WHERE slug = :slug"),
            {"slug": slug}
        ).scalar()

        if not discovery_id:
            abort(404)

        # Перенаправляем на основной маршрут с ID
        return redirect(f"/discoveries/{discovery['id']}")