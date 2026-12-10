#the main file with which we start the application

from app import create_app
from apscheduler.schedulers.background import BackgroundScheduler
from app.services.ticket_service import retry_pending_tickets

app = create_app()


def scheduled_retry():

    with app.app_context():

        result = retry_pending_tickets()

        app.logger.warning(
            "Automatic retry result: %s", result
        )


scheduler = BackgroundScheduler()

scheduler.add_job(
    scheduled_retry,
    trigger="interval",
    minutes=1,
    id="pending_ticket_retry",
    replace_existing=True,
    max_instances=1,
    coalesce=True
)


if __name__ == "__main__":

    scheduler.start()

    try:
        app.run(debug=True, use_reloader=False)

    finally:
        scheduler.shutdown()