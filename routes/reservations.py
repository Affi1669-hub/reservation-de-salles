from flask import Blueprint, request, jsonify, render_template, redirect, url_for
from models import db, Reservation, Room
from datetime import datetime
from flask_login import login_required, current_user
from flask import flash
from utils import send_email
from models import User

reservation_bp = Blueprint('reservation', __name__)

@reservation_bp.route('/reservations/create', methods=['POST'])
@login_required
def create_reservation_form():
    rooms = Room.query.all()

    if request.method == 'POST':
        room_id = int(request.form.get('room_id'))
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')

        try:
            start_time = datetime.fromisoformat(start_time_str)
            end_time = datetime.fromisoformat(end_time_str)
        except ValueError:
            flash("Format de date invalide. Utilisez YYYY-MM-DD HH:MM:SS", "danger")
            return redirect(url_for('reservation.create_reservation_form'))

        if end_time <= start_time:
            flash("L'heure de fin doit être après l'heure de début", "danger")
            return redirect(url_for('reservation.create_reservation_form'))

        conflicting_reservations = Reservation.query.filter(
            Reservation.room_id == room_id,
            Reservation.start_time < end_time,
            Reservation.end_time > start_time
        ).all()

        if conflicting_reservations:
            flash("La salle est déjà réservée sur ce créneau", "danger")
            return redirect(url_for('reservation.create_reservation_form'))

        reservation = Reservation(
            room_id=room_id,
            user_id=current_user.id,
            start_time=start_time,
            end_time=end_time
        )
        db.session.add(reservation)
        db.session.commit()

        # Envoi d'email
        user = current_user
        if user.email:
            send_email(
                subject="Confirmation de réservation",
                recipient=user.email,
                body=f"Bonjour {user.email},\n\nVotre réservation pour la salle {reservation.room.name} a été confirmée.\n"
                     f"Début: {start_time}\nFin: {end_time}\n\nMerci d'utiliser notre service."
            )

        flash("Réservation créée avec succès", "success")
        return redirect(url_for("reservation.reservations_page"))

    return render_template('create_reservation.html', rooms=rooms)

@reservation_bp.route('/reservations/<int:reservation_id>', methods=['POST', 'DELETE'])
@login_required
def delete_reservation(reservation_id):
    """Supprime une réservation et envoie un email d'annulation."""
    reservation = Reservation.query.get_or_404(reservation_id)
    user = User.query.get(reservation.user_id)

    # PRÉCHARGER LES DONNÉES DONT ON A BESOIN AVANT suppression
    room_name = reservation.room.name
    start_time = reservation.start_time
    end_time = reservation.end_time

    db.session.delete(reservation)
    db.session.commit()

    # Utiliser les données préchargées
    if user and user.email:
        send_email(
            subject="Annulation de réservation",
            recipient=user.email,
            body=f"Bonjour {user.email},\n\nVotre réservation pour la salle {room_name} a été annulée.\n"
                 f"Début: {start_time}\nFin: {end_time}\n\nNous espérons vous revoir bientôt."
        )

    flash("Réservation annulée avec succès", "info")

    if request.method == "POST":
        return redirect(url_for("reservation.reservations_page"))

    return jsonify({'message': "Réservation annulée"})

@reservation_bp.route('/reservations/page', methods=['GET'])
def reservations_page():
    """Affiche la page HTML de toutes les réservations."""
    reservations = Reservation.query.all()
    rooms = Room.query.all()  # <-- ajoute ceci
    return render_template('reservation.html', reservations=reservations, rooms=rooms)  # <-- et passe 'rooms'

@reservation_bp.route('/api/reservations')
def api_reservations():
    """Retourne les réservations sous format JSON pour FullCalendar"""
    reservations = Reservation.query.all()
    events = [{
        'title': f"Salle {r.room_id}",
        'start': r.start_time.isoformat(),
        'end': r.end_time.isoformat(),
        'room_id': r.room_id
    } for r in reservations]

    return jsonify(events)
