BEGIN;

INSERT INTO public.auth_user (
    id,
    password,
    is_superuser,
    username,
    first_name,
    last_name,
    email,
    is_staff,
    is_active,
    date_joined
) VALUES (
    1,
    '!',
    false,
    'examen-ci',
    'Usuario',
    'Prueba',
    'examen@example.com',
    false,
    true,
    NOW()
);

INSERT INTO public.accounts_profile (
    id,
    user_id,
    ping_log_limit,
    token,
    check_limit,
    sms_limit,
    sms_sent,
    team_limit,
    sort,
    nag_period,
    call_limit,
    calls_sent,
    reports,
    tz
) VALUES (
    1,
    1,
    1000,
    '',
    100,
    0,
    0,
    10,
    'name',
    INTERVAL '0 seconds',
    0,
    0,
    '',
    'UTC'
);

INSERT INTO public.accounts_project (
    id,
    code,
    name,
    api_key,
    api_key_readonly,
    owner_id,
    badge_key,
    show_slugs
) VALUES (
    1,
    '11111111-1111-4111-8111-111111111111',
    'Proyecto Examen CI',
    '0123456789abcdef0123456789abcdef',
    '',
    1,
    'examen-ci-project',
    false
);

INSERT INTO public.api_check (
    id,
    code,
    status,
    timeout,
    name,
    created,
    grace,
    tags,
    n_pings,
    kind,
    schedule,
    tz,
    has_confirmation_link,
    "desc",
    project_id,
    methods,
    manual_resume,
    slug,
    failure_kw,
    filter_body,
    filter_subject,
    success_kw,
    start_kw,
    badge_key,
    filter_default_fail,
    filter_http_body
) VALUES (
    1,
    '22222222-2222-4222-8222-222222222222',
    'new',
    INTERVAL '1 day',
    'Check de prueba CI',
    NOW(),
    INTERVAL '1 hour',
    'examen',
    0,
    'simple',
    '* * * * *',
    'UTC',
    false,
    'Check ficticio para pruebas automatizadas',
    1,
    '',
    false,
    'check-de-prueba-ci',
    '',
    false,
    false,
    '',
    '',
    '33333333-3333-4333-8333-333333333333',
    false,
    false
);

SELECT setval(
    pg_get_serial_sequence('public.auth_user', 'id'), 1
);

SELECT setval(
    pg_get_serial_sequence('public.accounts_profile', 'id'), 1
);

SELECT setval(
    pg_get_serial_sequence('public.accounts_project', 'id'), 1
);

SELECT setval(
    pg_get_serial_sequence('public.api_check', 'id'), 1
);

COMMIT;
