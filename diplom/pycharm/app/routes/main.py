from flask import Blueprint, render_template, request, jsonify
from app.db import get_db
from sqlalchemy import text
from datetime import datetime


main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    with get_db() as conn:
    # Временные данные
        recent_discoveries = conn.execute(
            text("""
            select d.id, d.title, d.summary, d.image_url, d.slug, d.image_url, c.name as category_name, c.color_code
            from discoveries d
            left join categories c on d.category_id = c.id
            limit 3""")
        ).mappings().all()


        #  Случайные изображения для галереи
        random_images = conn.execute(
            text("""
                            SELECT ti.id, ti.title, ti.thumbnail_url, ti.image_url, t.name as telescope_name
                            FROM telescope_images ti
                            LEFT JOIN telescopes t ON ti.telescope_id = t.id
                            ORDER BY RANDOM()
                            LIMIT 6
                        """)
        ).mappings().all()

        #  Событие дня (по текущей дате)
        today = datetime.now()
        today_event = conn.execute(
            text("""
                            SELECT id, title, description, year
                            FROM timeline_events
                            WHERE EXTRACT(MONTH FROM event_date) = :month
                              AND EXTRACT(DAY FROM event_date) = :day
                            LIMIT 1
                        """),
            {"month": today.month, "day": today.day}
        ).mappings().first()

        #  Случайный объект космоса
        random_object = conn.execute(
            text("""
                            SELECT id, name, type, distance_light_years, image_url
                            FROM celestial_objects
                            ORDER BY RANDOM()
                            LIMIT 1
                        """)
        ).mappings().first()

        # Разделы сайта
        site_sections = conn.execute(
            text("""
                            SELECT name, slug, description, url, item_count, background_image
                            FROM site_sections
                            WHERE is_active = true
                            ORDER BY display_order
                        """)
        ).mappings().all()

    return render_template('index.html',
                           recent_discoveries=recent_discoveries,
                           gallery_images=random_images,
                           today_event=today_event,
                           random_object=random_object,
                           site_sections=site_sections
                           )

@main_bp.route('/search')
def search():
    """Страница поиска"""
    query = request.args.get('q', '').strip()
    search_type = request.args.get('type', 'all')  # all, discoveries, scientists, telescopes

    results = {
        'discoveries': [],
        'scientists': [],
        'telescopes': [],
        'objects': []
    }

    if query and len(query) >= 2:
        with get_db() as conn:
            # Поиск по открытиям
            if search_type in ['all', 'discoveries']:
                discoveries = conn.execute(
                    text("""
                        SELECT d.id, d.title, d.summary, d.image_url,
                               c.name as category_name, 'discovery' as type
                        FROM discoveries d
                        LEFT JOIN categories c ON d.category_id = c.id
                        WHERE d.title ILIKE :query 
                           OR d.summary ILIKE :query
                           OR d.full_content ILIKE :query
                        LIMIT 10
                    """),
                    {"query": f"%{query}%"}
                ).mappings().all()
                results['discoveries'] = discoveries

            # Поиск по учёным
            if search_type in ['all', 'scientists']:
                scientists = conn.execute(
                    text("""
                        SELECT s.id, s.first_name, s.last_name, s.country, s.image_url,
                               'scientist' as type
                        FROM scientists s
                        WHERE s.first_name ILIKE :query 
                           OR s.last_name ILIKE :query
                        LIMIT 10
                    """),
                    {"query": f"%{query}%"}
                ).mappings().all()
                results['scientists'] = scientists

            # Поиск по телескопам
            if search_type in ['all', 'telescopes']:
                telescopes = conn.execute(
                    text("""
                        SELECT t.id, t.name, t.type, t.location, t.image_url,
                               'telescope' as type
                        FROM telescopes t
                        WHERE t.name ILIKE :query 
                           OR t.description ILIKE :query
                        LIMIT 10
                    """),
                    {"query": f"%{query}%"}
                ).mappings().all()
                results['telescopes'] = telescopes

            # Поиск по объектам космоса
            if search_type in ['all', 'objects']:
                objects = conn.execute(
                    text("""
                        SELECT co.id, co.name, co.type, co.distance_light_years, co.image_url,
                               'celestial_object' as type
                        FROM celestial_objects co
                        WHERE co.name ILIKE :query 
                           OR co.description ILIKE :query
                        LIMIT 10
                    """),
                    {"query": f"%{query}%"}
                ).mappings().all()
                results['objects'] = objects

    return render_template('search.html',
                           query=query,
                           results=results,
                           search_type=search_type
                           )


@main_bp.route('/api/search/suggest')
def search_suggest():
    """API для автодополнения (AJAX)"""
    query = request.args.get('q', '').strip()

    if not query or len(query) < 2:
        return jsonify([])

    suggestions = []

    with get_db() as conn:
        # Открытия
        discoveries = conn.execute(
            text("""
                SELECT id, title, 'discovery' as type
                FROM discoveries
                WHERE title ILIKE :query
                LIMIT 5
            """),
            {"query": f"%{query}%"}
        ).mappings().all()

        for d in discoveries:
            suggestions.append({
                'title': d['title'],
                'type': 'Открытие',
                'url': f"/discoveries/{d['id']}",
                'icon': '🔭'
            })

        # Учёные
        scientists = conn.execute(
            text("""
                SELECT id, first_name, last_name, 'scientist' as type
                FROM scientists
                WHERE first_name ILIKE :query OR last_name ILIKE :query
                LIMIT 3
            """),
            {"query": f"%{query}%"}
        ).mappings().all()

        for s in scientists:
            suggestions.append({
                'title': f"{s['first_name']} {s['last_name']}",
                'type': 'Учёный',
                'url': f"/scientists/{s['id']}",
                'icon': '👨‍🔬'
            })

    return jsonify(suggestions)