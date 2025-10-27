import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

# Конфигурация базы данных
database_url = os.environ.get('DATABASE_URL')

if database_url:
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///family_tasks.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-12345')

# Инициализация базы данных
db = SQLAlchemy(app)

# Модель данных
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    assigned_to = db.Column(db.String(50), nullable=False)
    completed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Task {self.title}>'

# Создание таблиц
@app.before_request
def create_tables():
    try:
        db.create_all()
    except Exception as e:
        print(f"Error creating tables: {e}")

# Главная страница
@app.route('/')
def index():
    try:
        tasks = Task.query.order_by(Task.completed, Task.created_at.desc()).all()
        return render_template('index.html', tasks=tasks)
    except Exception as e:
        flash(f'Ошибка загрузки данных: {e}', 'error')
        return render_template('index.html', tasks=[])

# Добавление плана
@app.route('/add', methods=['GET', 'POST'])
def add_task():
    if request.method == 'POST':
        try:
            title = request.form['title']
            description = request.form['description']
            assigned_to = request.form['assigned_to']
            
            if not title or not assigned_to:
                flash('Пожалуйста, заполните все обязательные поля', 'error')
                return render_template('add_task.html')
            
            new_task = Task(
                title=title, 
                description=description, 
                assigned_to=assigned_to
            )
            
            db.session.add(new_task)
            db.session.commit()
            flash('План успешно добавлен!', 'success')
            return redirect(url_for('index'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка при добавлении плана: {e}', 'error')
            return render_template('add_task.html')
    
    return render_template('add_task.html')

# Отметка как выполненного
@app.route('/complete/<int:task_id>')
def complete_task(task_id):
    try:
        task = Task.query.get_or_404(task_id)
        task.completed = True
        db.session.commit()
        flash('План выполнен!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при обновлении плана: {e}', 'error')
    
    return redirect(url_for('index'))

# Возврат в невыполненные
@app.route('/uncomplete/<int:task_id>')
def uncomplete_task(task_id):
    try:
        task = Task.query.get_or_404(task_id)
        task.completed = False
        db.session.commit()
        flash('План возвращен в ожидание', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при обновлении плана: {e}', 'error')
    
    return redirect(url_for('index'))

# Удаление плана
@app.route('/delete/<int:task_id>')
def delete_task(task_id):
    try:
        task = Task.query.get_or_404(task_id)
        db.session.delete(task)
        db.session.commit()
        flash('План успешно удален!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Ошибка при удалении плана: {e}', 'error')
    
    return redirect(url_for('index'))

# Health check
@app.route('/health')
def health_check():
    return {'status': 'healthy', 'message': 'Family Plans App is running'}

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)