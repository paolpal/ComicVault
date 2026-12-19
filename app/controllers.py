from io import BytesIO
import os
import threading
import json
import time
import uuid
from flask import Response, redirect, send_file, url_for, abort, request, jsonify
from app import app, mongo
from app.models import Comic, Chapter
from app.repositories.mongo.chapter import ChapterRepository
from app.repositories.mongo.comic import ComicRepository
from app.services import ComicScanner, OptimizedComicScanner, ComicService
from app.services.scan_lock import acquire_scan_lock
from pymongo.errors import DuplicateKeyError, PyMongoError
from app.utils import convert_webp
from PIL import Image
import logging
import requests

logger = logging.getLogger(__name__)

def _comic_data(comic, include_chapters=False):
    # Expose only fields needed by the interface, never filesystem paths or IDs.
    fields = ('title', 'original_title', 'author', 'plot', 'year', 'genres', 'slug')
    result = {field: getattr(comic, field, None) for field in fields}
    if include_chapters:
        chapter_fields = ('title', 'number', 'seq_number', 'page_count', 'rtl')
        result['chapters'] = [
            {field: getattr(chapter, field, None) for field in chapter_fields}
            for chapter in comic.chapters
        ]
    return result


def _read_scan_status(scan_id=None):
    status = mongo.db['scan_status'].find_one({'_id': 'library'})
    if scan_id and (not status or status.get('scan_id') != scan_id):
        return {'scan_id': scan_id, 'state': 'starting', 'message': 'Preparazione della scansione.'}
    if not status:
        return {'state': 'idle', 'message': ''}
    if status.get('state') == 'running':
        lock = acquire_scan_lock()
        if lock is not None:
            try:
                # A worker may have died while scanning. Do not leave a stale
                # running indicator after its process has released the lock.
                mongo.db['scan_status'].update_one(
                    {'_id': 'library', 'scan_id': status.get('scan_id'), 'state': 'running'},
                    {'$set': {'state': 'failed', 'message': 'Scansione interrotta. Riprova.'}})
                status['state'] = 'failed'
                status['message'] = 'Scansione interrotta. Riprova.'
            finally:
                lock.close()
    return {key: status[key] for key in ('scan_id', 'state', 'message', 'processed', 'total') if key in status}


class ComicController:
    @app.route('/api/comics')
    def list_comics():
        comics = ComicRepository(mongo).list_all()
        return jsonify([_comic_data(comic) for comic in comics])

    @app.route('/api/comics/<string:comic_slug>')
    def comic_details(comic_slug):
        comic = ComicRepository(mongo).get_by_slug(comic_slug)
        if comic is None:
            abort(404, description="Comic not found.")
        return jsonify(comic=_comic_data(comic, include_chapters=True),
                       chapters_per_page=app.config['CHAPTERS_PER_PAGE'])

    @app.route('/comic/<string:comic_slug>/chapter/<float:chapter_seq_number>/<int:page_number>')
    def view_page(comic_slug, chapter_seq_number, page_number):
        """
        Visualizza una pagina specifica di un capitolo di un fumetto.
        """
        print(f"Requesting page {page_number} of chapter {chapter_seq_number} for comic {comic_slug}")
        try:
            comic_slug = str(comic_slug)
            chapter_seq_number = float(chapter_seq_number)
            page_number = int(page_number)
            result = ComicService.get_page_image(comic_slug, chapter_seq_number, page_number)
            if result is None:
                abort(404, description="Page not found.")
            image_data, mimetype = result
            
            resolution = request.cookies.get('image_resolution', 'high')
            if resolution in ['low', 'medium']:
                try:
                    image = Image.open(BytesIO(image_data))
                    max_size = 800 if resolution == 'low' else 1200
                    image.thumbnail((max_size, max_size))
                    buffer = BytesIO()
                    fmt = image.format if image.format else ('PNG' if mimetype == 'image/png' else 'JPEG')
                    image.save(buffer, format=fmt)
                    buffer.seek(0)
                    return send_file(buffer, mimetype=mimetype)
                except Exception as e:
                    logger.error(f"Error resizing image: {e}")
                    return send_file(BytesIO(image_data), mimetype=mimetype)
                    
            return send_file(BytesIO(image_data), mimetype=mimetype)
        except FileNotFoundError:
            abort(404, description="Page not found.")
        except Exception as e:
            abort(500, description=str(e))

    @app.route('/comic/<string:comic_slug>/cover')
    def view_comic_cover(comic_slug):
        """
        Visualizza la copertina di un fumetto.
        """
        try:
            comic_slug = str(comic_slug)
            logger.info(f"Requesting cover for comic {comic_slug}")
            comic_repo = ComicRepository(mongo)
            comic = comic_repo.get_by_slug(comic_slug)
            logger.info(f"Comic retrieved: {comic}")
            if not comic:
                logger.error(f"Comic with slug {comic_slug} not found.")
                abort(404, description="Comic not found.")
            if 'cover' not in comic.__dict__ or not comic['cover']:
                cover_url = url_for('static', filename='images/comic.jpg')
                return redirect(cover_url)
            else:
                cover_url = comic['cover']
                logger.info(f"Cover URL: {cover_url}")
                
                # Gestione cover remote
                if cover_url.startswith('http://') or cover_url.startswith('https://'):
                    logger.info(f"Fetching remote cover: {cover_url}")
                    response = requests.get(cover_url, timeout=10)
                    response.raise_for_status()
                    
                    image_data = response.content
                    content_type = response.headers.get('Content-Type', '')
                    
                    # Controlla se è WebP
                    if 'webp' in content_type.lower() or cover_url.lower().endswith('.webp'):
                        logger.info("Converting WebP to JPG/PNG")
                        converted_data, ext = convert_webp(image_data)
                        mimetype = 'image/png' if ext == '.png' else 'image/jpeg'
                        return send_file(BytesIO(converted_data), mimetype=mimetype)
                    else:
                        # Restituisci l'immagine così com'è
                        mimetype = content_type if content_type.startswith('image/') else 'image/jpeg'
                        return send_file(BytesIO(image_data), mimetype=mimetype)
                else:
                    # Cover locale
                    cover_path = os.path.join(comic['path'], cover_url)
                    logger.info(f"Serving local cover: {cover_path}")
                    
                    # Controlla se è WebP locale
                    if cover_path.lower().endswith('.webp'):
                        with open(cover_path, 'rb') as f:
                            webp_data = f.read()
                        converted_data, ext = convert_webp(webp_data)
                        mimetype = 'image/png' if ext == '.png' else 'image/jpeg'
                        return send_file(BytesIO(converted_data), mimetype=mimetype)
                    else:
                        return send_file(cover_path, mimetype='image/jpeg')
                        
        except requests.RequestException as e:
            logger.error(f"Error fetching remote cover for comic {comic_slug}: {e}")
            # Fallback a immagine di default
            cover_url = url_for('static', filename='images/comic.jpg')
            return redirect(cover_url)
        except Exception as e:
            logger.error(f"Error while retrieving cover for comic {comic_slug}: {e}")
            abort(500, description=str(e))

    @app.route('/comic/<string:comic_slug>/<float:chapter_seq_number>/cover')
    def view_cover(comic_slug, chapter_seq_number):
        """
        Visualizza una pagina specifica di un capitolo di un fumetto con qualità ridotta.
        """
        print(f"Requesting cover for comic {comic_slug}, chapter {chapter_seq_number}")
        try:
            chapter_seq_number = float(chapter_seq_number)
            comic_slug = str(comic_slug)
            # Ottieni i dati dell'immagine e il tipo MIME dal servizio
            result = ComicService.get_page_image(comic_slug, chapter_seq_number, 0)
            if result is None:
                abort(404, description="Page not found.")
            image_data, mimetype = result
            
            # Apri l'immagine utilizzando Pillow
            image = Image.open(BytesIO(image_data))
            
            # Salva l'immagine in un buffer con qualità ridotta
            buffer = BytesIO()
            image.save(buffer, format=image.format, quality=1)  # Modifica 'quality' secondo le tue esigenze
            buffer.seek(0)
            
            # Restituisci l'immagine con qualità ridotta
            return send_file(buffer, mimetype=mimetype)
        
        except FileNotFoundError:
            abort(404, description="Page not found.")
        except Exception as e:
            abort(500, description=str(e))

        
    @app.route('/api/scans', methods=['POST'])
    def start_scan():
        lock = acquire_scan_lock()
        if lock is None:
            return jsonify(state='running', message='Una scansione è già in corso.'), 409

        scan_id = uuid.uuid4().hex
        directory = app.config['COMICS_FOLDER']

        def update_status(state, message, **extra):
            status = dict(scan_id=scan_id, state=state, message=message, **extra)
            mongo.db['scan_status'].update_one({'_id': 'library'}, {'$set': status}, upsert=True)

        def run_scan():
            try:
                update_status('running', 'Preparazione della scansione.', processed=0, total=None)
                mongo.db['comics'].create_index('path', unique=True, name='unique_comic_path')
                def progress(processed, total):
                    update_status('running', 'Scansione in corso: %s / %s fumetti.' % (processed, total),
                                  processed=processed, total=total)
                scanner = OptimizedComicScanner(directory, mongo)
                scanner.library_read_only = app.config['LIBRARY_READ_ONLY']
                scanner.progress_callback = progress
                scanner.scan_and_register_comics()
                update_status('completed', 'Scansione completata.')
            except Exception as exc:
                logger.exception('Comic scan failed')
                message = ('Scansione impossibile: percorsi duplicati nel database.'
                           if isinstance(exc, DuplicateKeyError) else 'Scansione non riuscita: ' + str(exc))
                try:
                    update_status('failed', message)
                except Exception:
                    logger.exception('Cannot save scan status')
            finally:
                lock.close()

        try:
            threading.Thread(target=run_scan, daemon=True).start()
        except Exception:
            lock.close()
            logger.exception('Cannot start scan thread')
            return jsonify(state='failed', message='Impossibile avviare la scansione.'), 503
        return jsonify(scan_id=scan_id, state='starting'), 202

    @app.route('/scan')
    def scan_comics():
        # Preserve old bookmarks; the interface itself uses POST /api/scans.
        response, status = ComicController.start_scan()
        if status == 202:
            return redirect('/?scan=started')
        if status == 409:
            return redirect('/?scan=running')
        return response, status

    @app.route('/api/scans/status')
    @app.route('/scan/status')
    def scan_status():
        try:
            return jsonify(_read_scan_status(request.args.get('scan_id')))
        except PyMongoError:
            logger.exception('Cannot read scan status')
            return jsonify(state='failed', message='Stato della scansione non disponibile.'), 503

    @app.route('/api/scans/events')
    def scan_events():
        scan_id = request.args.get('scan_id')
        def events():
            last = None
            while True:
                try:
                    status = _read_scan_status(scan_id)
                except PyMongoError:
                    status = {'state': 'unavailable', 'message': 'Stato della scansione non disponibile.'}
                payload = json.dumps(status, ensure_ascii=True, separators=(',', ':'))
                if payload != last:
                    yield 'data: ' + payload + '\n\n'
                    last = payload
                else:
                    yield ': heartbeat\n\n'
                time.sleep(2)
        return Response(events(), mimetype='text/event-stream', headers={
            'Cache-Control': 'no-cache, no-transform', 'X-Accel-Buffering': 'no'})
