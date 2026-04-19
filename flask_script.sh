source .env/bin/activate;
export FLASK_FRONTEND_URL=http://sanitize.yourwebsite.com/;
export FLASK_APP=mainapp;
export FLASK_DEBUG=true;
flask run -h0.0.0.0 -p 7100;