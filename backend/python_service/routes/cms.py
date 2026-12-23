"""Landing page CMS blueprint."""

from flask import Blueprint, jsonify

from backend.python_service.extensions import db
from backend.python_service.middleware.auth import log_activity, require_role
from backend.python_service.models import LandingPageItem, LandingPageSection
from backend.python_service.schemas.validators import (
    ValidationError,
    get_json_body,
    optional_int,
    require_int,
    require_str,
    validate_url,
)

cms_bp = Blueprint("cms", __name__)


@cms_bp.route("/api/public/landing-content", methods=["GET"])
def get_landing_content():
    sections = LandingPageSection.query.order_by(LandingPageSection.order.asc()).all()
    return jsonify([s.to_dict() for s in sections]), 200


@cms_bp.route("/api/admin/landing-content/section", methods=["POST"])
@require_role("admin")
def add_landing_section():
    data = get_json_body()
    title = require_str(data, "title", min_len=2, max_len=100)
    order = optional_int(data, "order", min_val=0, max_val=999) or 0

    if LandingPageSection.query.filter_by(title=title).first():
        return jsonify({"error": "Section title already exists", "code": "CONFLICT"}), 409

    section = LandingPageSection(title=title, order=order)
    db.session.add(section)
    db.session.flush()
    log_activity("CREATE_CMS_SECTION", "cms_section", section.id, title)
    db.session.commit()
    return jsonify({"message": "Section added", "section": section.to_dict()}), 201


@cms_bp.route("/api/admin/landing-content/section/<int:section_id>", methods=["DELETE"])
@require_role("admin")
def delete_landing_section(section_id: int):
    section = db.session.get(LandingPageSection, section_id)
    if not section:
        return jsonify({"error": "Section not found", "code": "NOT_FOUND"}), 404

    title = section.title
    db.session.delete(section)
    log_activity("DELETE_CMS_SECTION", "cms_section", section_id, f"Deleted {title}")
    db.session.commit()
    return jsonify({"message": "Section deleted"}), 200


@cms_bp.route("/api/admin/landing-content/item", methods=["POST"])
@require_role("admin")
def add_landing_item():
    data = get_json_body()
    title = require_str(data, "title", min_len=1, max_len=100)
    section_id = require_int(data, "section_id", min_val=1)
    link = validate_url(data.get("link", "#"), "link", allow_hash=True, allow_relative=True) or "#"
    order = optional_int(data, "order", min_val=0, max_val=999) or 0

    if not db.session.get(LandingPageSection, section_id):
        raise ValidationError("Parent section not found.", "section_id")

    item = LandingPageItem(title=title, link=link, order=order, section_id=section_id)
    db.session.add(item)
    db.session.flush()
    log_activity("CREATE_CMS_ITEM", "cms_item", item.id, title)
    db.session.commit()
    return jsonify({"message": "Item added", "item": item.to_dict()}), 201


@cms_bp.route("/api/admin/landing-content/item/<int:item_id>", methods=["DELETE"])
@require_role("admin")
def delete_landing_item(item_id: int):
    item = db.session.get(LandingPageItem, item_id)
    if not item:
        return jsonify({"error": "Item not found", "code": "NOT_FOUND"}), 404

    title = item.title
    db.session.delete(item)
    log_activity("DELETE_CMS_ITEM", "cms_item", item_id, f"Deleted {title}")
    db.session.commit()
    return jsonify({"message": "Item deleted"}), 200
