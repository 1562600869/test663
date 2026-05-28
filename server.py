#!/usr/bin/env python3
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import os

import db

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def send_file(self, filepath, content_type):
        if os.path.exists(filepath):
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            with open(filepath, 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/':
            self.send_file('index.html', 'text/html; charset=utf-8')
        elif path == '/style.css':
            self.send_file('style.css', 'text/css; charset=utf-8')
        elif path == '/app.js':
            self.send_file('app.js', 'application/javascript; charset=utf-8')
        elif path == '/api/projects':
            projects = db.get_all_projects()
            self.send_json(projects)
        elif path == '/api/financial':
            summary = db.get_financial_summary()
            self.send_json(summary)
        elif path.startswith('/api/projects/'):
            parts = path.split('/')
            if path.endswith('/todos'):
                project_id = int(parts[-2])
                todos = db.get_todos_by_project(project_id)
                self.send_json(todos)
            else:
                project_id = int(parts[-1])
                project = db.get_project(project_id)
                if project:
                    self.send_json(project)
                else:
                    self.send_json({'error': 'Project not found'}, 404)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body) if body else {}

        if path == '/api/projects':
            project_id = db.create_project(
                data['client_name'],
                data['project_name'],
                data['stage'],
                data['start_date'],
                data['expected_delivery_date'],
                int(data['contract_amount'])
            )
            self.send_json({'id': project_id, 'status': 'success'})
        elif path.startswith('/api/projects/') and path.endswith('/todos'):
            parts = path.split('/')
            project_id = int(parts[-2])
            try:
                todo_id = db.create_todo(
                    project_id,
                    data['task_name'],
                    data['priority']
                )
                self.send_json({'id': todo_id, 'status': 'success'})
            except ValueError as e:
                self.send_json({'error': str(e)}, 400)
        else:
            self.send_json({'error': 'Not found'}, 404)

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        data = json.loads(body) if body else {}

        if path.startswith('/api/projects/'):
            parts = path.split('/')
            project_id = int(parts[-1])
            if 'stage' in data:
                db.update_project_stage(project_id, data['stage'])
            if 'received_amount' in data:
                db.update_project_received(project_id, int(data['received_amount']))
            self.send_json({'status': 'success'})
        elif path.startswith('/api/todos/'):
            todo_id = int(path.split('/')[-1])
            db.toggle_todo(todo_id)
            self.send_json({'status': 'success'})
        else:
            self.send_json({'error': 'Not found'}, 404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith('/api/projects/'):
            project_id = int(path.split('/')[-1])
            db.delete_project(project_id)
            self.send_json({'status': 'success'})
        elif path.startswith('/api/todos/'):
            todo_id = int(path.split('/')[-1])
            db.delete_todo(todo_id)
            self.send_json({'status': 'success'})
        else:
            self.send_json({'error': 'Not found'}, 404)

    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    db.init_db()
    server = HTTPServer(('localhost', 8080), Handler)
    print('Server running at http://localhost:8080')
    server.serve_forever()
