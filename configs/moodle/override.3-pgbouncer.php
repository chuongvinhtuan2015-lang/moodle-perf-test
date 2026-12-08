<?php
$CFG->wwwroot   = 'http://localhost:8088';
$CFG->dbhost    = 'moodle-pgbouncer';
$CFG->dboptions['dbport'] = 6432;

$CFG->session_handler_class = '\core\session\redis';
$CFG->session_redis_host = 'moodle-redis';
$CFG->session_redis_port = 6379;
$CFG->session_redis_database = 0;
$CFG->session_redis_prefix = 'mdl_sess_';
$CFG->session_redis_acquire_lock_timeout = 120;
$CFG->session_redis_lock_expire = 7200;
$CFG->session_redis_serializer_use_igbinary = true;
