import azure.functions as func
import logging
import json

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

# Stockage en mémoire des tâches (pour l'exercice)
tasks = [
    {"id": 1, "title": "Apprendre Azure Functions", "completed": False},
    {"id": 2, "title": "Déployer en production", "completed": False}
]
next_id = 3


# Exercice 1: GET /api/tasks
@app.route(route="tasks", methods=["GET"])
def get_tasks(req: func.HttpRequest) -> func.HttpResponse:
    logging.info('GET /api/tasks - Récupération de la liste des tâches')

    return func.HttpResponse(
        json.dumps({"tasks": tasks}),
        status_code=200,
        mimetype="application/json"
    )


# Exercice 2: POST /api/tasks
@app.route(route="tasks", methods=["POST"])
def create_task(req: func.HttpRequest) -> func.HttpResponse:
    global next_id
    logging.info('POST /api/tasks - Création d\'une nouvelle tâche')

    try:
        req_body = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({"error": "Body JSON invalide"}),
            status_code=400,
            mimetype="application/json"
        )

    title = req_body.get('title')
    if not title:
        return func.HttpResponse(
            json.dumps({"error": "Le champ 'title' est requis"}),
            status_code=400,
            mimetype="application/json"
        )

    new_task = {
        "id": next_id,
        "title": title,
        "completed": False
    }
    tasks.append(new_task)
    next_id += 1

    # Envoyer un message dans la queue pour notification (Exercice 5)
    # Note: Le message sera traité par le Queue Trigger

    return func.HttpResponse(
        json.dumps(new_task),
        status_code=201,
        mimetype="application/json"
    )


# Exercice 3: PUT /api/tasks/{id}/complete
@app.route(route="tasks/{id}/complete", methods=["PUT"])
def complete_task(req: func.HttpRequest) -> func.HttpResponse:
    task_id = req.route_params.get('id')
    logging.info(f'PUT /api/tasks/{task_id}/complete - Marquage tâche comme complétée')

    try:
        task_id = int(task_id)
    except (ValueError, TypeError):
        return func.HttpResponse(
            json.dumps({"error": "ID invalide"}),
            status_code=400,
            mimetype="application/json"
        )

    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True
            return func.HttpResponse(
                json.dumps(task),
                status_code=200,
                mimetype="application/json"
            )

    return func.HttpResponse(
        json.dumps({"error": f"Tâche avec l'id {task_id} non trouvée"}),
        status_code=404,
        mimetype="application/json"
    )


# Exercice 4: Timer Trigger - Stats toutes les heures
@app.timer_trigger(schedule="0 0 * * * *", arg_name="timer", run_on_startup=False)
def stats_timer(timer: func.TimerRequest) -> None:
    if timer.past_due:
        logging.info('Le timer est en retard!')

    total = len(tasks)
    completed = sum(1 for t in tasks if t["completed"])
    pending = total - completed

    logging.info(f'Stats: {total} tâches totales, {completed} complétée(s), {pending} en cours')


# Exercice 5: Queue Trigger - Notification création tâche
@app.queue_trigger(arg_name="msg", queue_name="task-notifications", connection="AzureWebJobsStorage")
def notification_queue(msg: func.QueueMessage) -> None:
    message_content = msg.get_body().decode('utf-8')
    logging.info(f'Notification reçue: {message_content}')

    try:
        task_data = json.loads(message_content)
        logging.info(f'Nouvelle tâche créée - ID: {task_data.get("id")}, Titre: {task_data.get("title")}')
    except json.JSONDecodeError:
        logging.info(f'Message reçu (non-JSON): {message_content}')
