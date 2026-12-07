from flask import Blueprint, render_template

gallery_bp = Blueprint('gallery', __name__)

@gallery_bp.route('/')
def gallery_index():
    return render_template('gallery.html')