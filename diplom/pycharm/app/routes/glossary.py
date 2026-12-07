from flask import Blueprint, render_template, request, jsonify
from app.db import get_db
from sqlalchemy import text

glossary_bp = Blueprint('glossary', __name__)


@glossary_bp.route('/')
def glossary_index():
    """Главная страница глоссария с алфавитным указателем и поиском"""
    search_query = request.args.get('q', '').strip()
    letter = request.args.get('letter', '').strip()

    with get_db() as conn:
        # Базовый запрос
        if search_query:
            # Поиск по термину или определению
            terms = conn.execute(
                text("""
                    SELECT gt.id, gt.term, gt.slug, gt.definition, c.name as category_name
                    FROM glossary_terms gt
                    left join categories c on gt.category_id = c.id
                    WHERE gt.term ILIKE :search 
                       OR gt.definition ILIKE :search
                       OR gt.advanced_definition ILIKE :search
                    ORDER BY gt.term
                """),
                {"search": f"%{search_query}%"}
            ).mappings().all()
        elif letter:
            # Фильтр по первой букве
            terms = conn.execute(
                text("""
                    SELECT gt.id, gt.term, gt.slug, gt.definition, c.name as category_name
                    FROM glossary_terms gt
                    left join categories c on gt.category_id = c.id
                    WHERE gt.term ILIKE :letter || '%'
                    ORDER BY gt.term
                """),
                {"letter": letter}
            ).mappings().all()
        else:
            # Все термины, сгруппированные по буквам
            terms = conn.execute(
                text("""
                    SELECT gt.id, gt.term, gt.slug, gt.definition, c.name as category_name
                    FROM glossary_terms gt
                    left join categories c on gt.category_id = c.id
                    ORDER BY gt.term
                """)
            ).mappings().all()

        # Все доступные буквы для навигации
        available_letters = conn.execute(
            text("""
                SELECT DISTINCT UPPER(SUBSTRING(term, 1, 1)) as letter
                FROM glossary_terms
                ORDER BY letter
            """)
        ).mappings().all()
        available_letters = [l['letter'] for l in available_letters]

        # Группировка терминов по первой букве (для отображения без фильтра)
        terms_by_letter = {}
        if not search_query and not letter:
            for t in terms:
                first_letter = t['term'][0].upper()
                if first_letter not in terms_by_letter:
                    terms_by_letter[first_letter] = []
                terms_by_letter[first_letter].append(t)

    return render_template('glossary.html',
                           terms=terms,
                           terms_by_letter=terms_by_letter,
                           search_query=search_query,
                           selected_letter=letter,
                           available_letters=available_letters
                           )


@glossary_bp.route('/term/<slug>')
def term_detail(slug):
    """Детальная страница термина (альтернативный вариант с отдельной страницей)"""
    with get_db() as conn:
        term = conn.execute(
            text("""
                SELECT gt.id, gt.term, gt.slug, gt.definition, gt.advanced_definition, c.name as category_name
                FROM glossary_terms gt
                left join categories c on gt.category_id = c.id
                WHERE gt.slug = :slug
            """),
            {"slug": slug}
        ).mappings().first()

        if not term:
            return render_template('404.html'), 404

    return render_template('term_detail.html', term=term)