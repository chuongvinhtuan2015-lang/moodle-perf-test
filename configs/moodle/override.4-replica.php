<?php
$CFG->wwwroot   = 'http://localhost:8088';
$CFG->dbhost    = 'moodle-pgbouncer';
$CFG->dbname    = 'moodle';
$CFG->dboptions = array(
    'dbpersist' => 0,
    'dbport'    => 6432,
    'dbsocket'  => '',
    'readonly'  => array(
        'instance' => array(
            array(
                'dbhost' => 'moodle-pgbouncer',
                'dbport' => 6432,
                'dbname' => 'moodle_ro',
                'dbuser' => 'moodleuser',
                'dbpass' => 'moodlepassword',
            ),
        ),
        'connecttimeout' => 2,
        'latency'        => 0.02,
    ),
);

$CFG->session_handler_class = '\core\session\redis';
$CFG->session_redis_host = 'moodle-redis';
$CFG->session_redis_port = 6379;
$CFG->session_redis_database = 0;
$CFG->session_redis_prefix = 'mdl_sess_';
$CFG->session_redis_acquire_lock_timeout = 120;
$CFG->session_redis_lock_expire = 7200;
$CFG->session_redis_serializer_use_igbinary = true;