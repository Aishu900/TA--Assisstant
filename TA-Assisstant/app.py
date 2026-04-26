import os
from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

# Correctly path the database for AWS/Linux environments
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'grading.db')
app.config['SECRET_KEY'] = 'cincinnati_ta_secret'
db = SQLAlchemy(app)

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    points = db.Column(db.Integer, default=0)

class GradingLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100))
    feedback_id = db.Column(db.Integer, db.ForeignKey('feedback.id'))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    # The relationship allows us to see the snippet details from a log entry
    feedback = db.relationship('Feedback', backref='logs')

with app.app_context():
    db.create_all()

@app.route('/')
def dashboard():
    snippets = Feedback.query.all()
    course_stats = db.session.query(Feedback.course, db.func.count(Feedback.id)).group_by(Feedback.course).all()
    return render_template('dashboard.html', snippets=snippets, total=len(snippets), stats=course_stats)

@app.route('/manage', methods=['GET', 'POST'])
def manage():
    if request.method == 'POST':
        new_f = Feedback(
            course=request.form['course'],
            category=request.form['category'],
            comment=request.form['comment'],
            points=request.form['points']
        )
        db.session.add(new_f)
        db.session.commit()
        return redirect(url_for('manage'))
    snippets = Feedback.query.all()
    return render_template('manage.html', snippets=snippets)

@app.route('/log_use', methods=['POST'])
def log_use():
    student_name = request.form.get('student_name')
    feedback_id = request.form.get('feedback_id')
    if not student_name or not feedback_id:
        return redirect(url_for('dashboard'))
    new_log = GradingLog(student_name=student_name, feedback_id=feedback_id)
    db.session.add(new_log)
    db.session.commit()
    return redirect(url_for('post_success', log_id=new_log.id))

@app.route('/success/<int:log_id>')
def post_success(log_id):
    log_entry = GradingLog.query.get_or_404(log_id)
    # UC SSO Canvas link as per your project requirement
    canvas_login_url = "https://login.uc.edu/idp/profile/SAML2/Redirect/SSO?execution=e1s2" 
    return render_template('success.html', log=log_entry, canvas_url=canvas_login_url)

@app.route('/history')
def history():
    logs = GradingLog.query.order_by(GradingLog.timestamp.desc()).all()
    return render_template('history.html', logs=logs)

@app.route('/delete/<int:id>')
def delete(id):
    item = Feedback.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    return redirect(url_for('manage'))

@app.route('/insights')
def insights():
    cat_stats = db.session.query(Feedback.category, db.func.count(Feedback.id)).group_by(Feedback.category).all()
    return render_template('insights.html', 
                           labels=[s[0] for s in cat_stats], 
                           values=[s[1] for s in cat_stats])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)