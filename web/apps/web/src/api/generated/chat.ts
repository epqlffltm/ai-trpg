// web/apps/web/src/api/generated/chat.ts
// docs/api/chat.openapi.json 에서 만든 타입. 손으로 고치지 않는다(npm run gen:api).

export interface paths {
    "/api/v1/chat/achievements": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Achievements
         * @description 그 캐릭터에서 내가 받은 업적들.
         */
        get: operations["list_achievements_api_v1_chat_achievements_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/achievements/mine": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Mine
         * @description 내가 받은 업적 전부. 모든 캐릭터의 것이고 받은 때가 늦은 것부터다(?limit=&offset=).
         */
        get: operations["list_mine_api_v1_chat_achievements_mine_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/achievements/rates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Rates
         * @description 그 캐릭터의 업적마다 받은 사람의 수와 대화한 사람의 수. 로그인하지 않아도 본다.
         */
        get: operations["read_rates_api_v1_chat_achievements_rates_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/admin/message-reports": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Reports
         * @description 열린 신고의 목록. minor 가 먼저, 그다음 오래된 것부터. 대화의 글은 싣지 않는다.
         */
        get: operations["list_reports_api_v1_chat_admin_message_reports_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/admin/message-reports/{report_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Report
         * @description 신고 하나와 굳힌 대화의 글. 볼 때마다 감사 기록에 남는다(사유가 필수다). 없으면 404 다.
         */
        get: operations["read_report_api_v1_chat_admin_message_reports__report_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/admin/message-reports/{report_id}/outcome": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Handle Report
         * @description 신고를 처리한다. 없으면 404, 이미 처리했으면 409 다.
         */
        put: operations["handle_report_api_v1_chat_admin_message_reports__report_id__outcome_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Conversations
         * @description 내 대화의 목록. 최근에 말한 것부터다. 가격 목록은 DB 를 읽기 전에 받는다(바깥을 기다리며 연결을 쥐지 않는다).
         */
        get: operations["list_conversations_api_v1_chat_conversations_get"];
        put?: never;
        /**
         * Start Conversation
         * @description 대화를 시작한다. 캐릭터의 마지막 판과 페르소나를 가져와 고정한다. 모델은 지난번 것이거나 고른 것이다.
         *     뜻으로 찾기를 켰으면 판의 로어북 항목을 벡터로 바꾸는 일을 맡긴다(따로 돈다, app/lore/indexing.py).
         */
        post: operations["start_conversation_api_v1_chat_conversations_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Conversation
         * @description 대화 하나. 지금 보고 있는 가지의 말들까지. 가격 목록은 DB 를 읽기 전에 받는다.
         */
        get: operations["read_conversation_api_v1_chat_conversations__conversation_id__get"];
        put?: never;
        post?: never;
        /**
         * Delete Conversation
         * @description 대화를 지운다. 목록과 읽기에 더는 나오지 않는다. 그 대화의 장면 그림은 asset 에서 지운다(#983).
         */
        delete: operations["delete_conversation_api_v1_chat_conversations__conversation_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/actions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Act
         * @description 행동한다. 지도에서 이동(move), 물건 쓰기(use), 건네기(give, 한마디를 덧붙일 수 있다).
         *     서버가 할 수 있는지 보고 상태를 바꾼 뒤, 모델의 반응을 흘려보낸다. 반응을 받으니 한 번 청구한다.
         *     turn 의 user_message 가 행동 말(role action)이다(한마디를 덧붙였으면 그 한마디이고 action 이 행동 말이다).
         *     SSE 의 모양은 말 보내기와 같다.
         */
        post: operations["act_api_v1_chat_conversations__conversation_id__actions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/bookmarks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Bookmarks
         * @description 대화의 책갈피들.
         */
        get: operations["list_bookmarks_api_v1_chat_conversations__conversation_id__bookmarks_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/bookmarks/{message_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Put Bookmark
         * @description 그 말에 책갈피를 단다. 이미 있으면 메모만 바꾼다.
         */
        put: operations["put_bookmark_api_v1_chat_conversations__conversation_id__bookmarks__message_id__put"];
        post?: never;
        /**
         * Remove Bookmark
         * @description 그 말의 책갈피를 뗀다.
         */
        delete: operations["remove_bookmark_api_v1_chat_conversations__conversation_id__bookmarks__message_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/branch": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Choose Branch
         * @description 다른 대안의 가지를 본다. 그 말 아래에서 가장 나중에 생긴 말이 끝이 된다. 바뀐 대화를 돌려준다.
         */
        put: operations["choose_branch_api_v1_chat_conversations__conversation_id__branch_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/messages": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Send Message
         * @description 말을 보낸다. 사람의 말을 저장하고 모델의 답을 흘려보낸다. 끊겨도 서버는 끝까지 답을 저장한다.
         *     edit_of 가 있으면 그 사람의 말을 고친 새 가지다(원본은 남는다). 캐릭터의 말이면 422 not_editable.
         *     말이 "/이름"으로 시작하면 그 단축어의 본문이 이번 답의 프롬프트에 붙는다(app/shortcuts). 없는 이름이면 그냥 글이다.
         */
        post: operations["send_message_api_v1_chat_conversations__conversation_id__messages_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/model": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Change Model
         * @description 대화의 모델을 바꾼다. 다음 말부터 그 모델로 쓰고 그 모델의 값으로 청구한다. 바꾼 모델을 돌려준다.
         */
        put: operations["change_model_api_v1_chat_conversations__conversation_id__model_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/notes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Notes
         * @description 대화의 기억 메모들.
         */
        get: operations["list_notes_api_v1_chat_conversations__conversation_id__notes_get"];
        put?: never;
        /**
         * Add Note
         * @description 기억 메모를 더한다. 다음 말부터 모델에 간다.
         */
        post: operations["add_note_api_v1_chat_conversations__conversation_id__notes_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/notes/{note_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete Note
         * @description 기억 메모를 지운다.
         */
        delete: operations["delete_note_api_v1_chat_conversations__conversation_id__notes__note_id__delete"];
        options?: never;
        head?: never;
        /**
         * Edit Note
         * @description 기억 메모를 고친다.
         */
        patch: operations["edit_note_api_v1_chat_conversations__conversation_id__notes__note_id__patch"];
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/notes/{note_id}/accept": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Accept Note
         * @description 요약이 제안한 메모를 받아들인다. 다음 말부터 모델에 간다. 버리려면 지운다.
         */
        post: operations["accept_note_api_v1_chat_conversations__conversation_id__notes__note_id__accept_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/references": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Change References
         * @description 대화의 참고 자료(SRD 5.1, 위키백과)를 켜거나 끈다(#1338). 다음 말부터 카드에 섞는다. 값을 더 받지 않는다.
         *     판이 허용하지 않는데 켜면 422 references_not_allowed 다. 답을 쓰는 중에도 바꿀 수 있다(그 답은 바꾸기 전의 값이다).
         */
        put: operations["change_references_api_v1_chat_conversations__conversation_id__references_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/shortcuts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Shortcuts
         * @description 그 대화에서 고를 수 있는 단축어들. 본문은 싣지 않는다.
         */
        get: operations["list_shortcuts_api_v1_chat_conversations__conversation_id__shortcuts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/snapshots": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Snapshots
         * @description 그 대화의 그림들. 만든 차례다.
         */
        get: operations["list_snapshots_api_v1_chat_conversations__conversation_id__snapshots_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Summary
         * @description 지금 가지의 굴리는 요약. 아직 없으면 null 이다.
         */
        get: operations["read_summary_api_v1_chat_conversations__conversation_id__summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/conversations/{conversation_id}/transcript": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Download Transcript
         * @description 내 대화의 기록. 지금 보고 있는 가지의 말들이다. 없거나 볼 수 없는 대화면 404.
         */
        get: operations["download_transcript_api_v1_chat_conversations__conversation_id__transcript_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/gallery": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Unlocks
         * @description 내가 연 이벤트 씬들. 최근에 연 것부터다.
         */
        get: operations["list_unlocks_api_v1_chat_gallery_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/generations/{generation_id}/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop Generation
         * @description 모델을 부르는 것을 멈춘다(공급자의 호출도 끊는다).
         *     받은 만큼 partial 로 저장하고 청구한다. 받은 글이 없으면 반환한다.
         *
         *     이 서버에서 도는 생성이면 바로 멈춘다. 아니면 DB 로 내 생성이 도는 중인지 보고 모든 서버에 알린다(#674).
         *     멈출 생성이 없으면(끝났다, 남의 것이다, 없다) 404 generation_not_running 이다.
         */
        post: operations["stop_generation_api_v1_chat_generations__generation_id__stop_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Me
         * @description 토큰이 유효하면 그 주인의 ID 를 돌려준다.
         */
        get: operations["read_me_api_v1_chat_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/messages/{message_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /**
         * Edit Message
         * @description 캐릭터의 말을 그 자리에서 고친다(상대의 말 고치기). 고친 표시(edited)가 붙고 선택지는 지워진다. 청구하지 않는다.
         *     사람의 말은 422 not_editable(말 보내기의 edit_of 로 새 가지를 만든다). 답을 쓰는 중이면 409.
         */
        patch: operations["edit_message_api_v1_chat_messages__message_id__patch"];
        trace?: never;
    };
    "/api/v1/chat/messages/{message_id}/continue": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Continue Message
         * @description 끊긴 답(partial)에 이어 쓴다. 지금 가지의 끝인 말만 된다.
         *
         *     새 호출이라 새로 청구한다. SSE 의 turn 에 continues(그 말의 id)가 실리고, delta 는 그 말 끝에 붙일 글이다.
         *     done 의 말은 이어 붙인 그 말 전체다. 다 쓰면 complete, 또 끊기면 partial 이라 다시 이어 쓸 수 있다.
         */
        post: operations["continue_message_api_v1_chat_messages__message_id__continue_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/messages/{message_id}/regenerate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Regenerate
         * @description 그 말에 다시 답한다.
         *     캐릭터의 답이면 같은 사람의 말에 새 대안을, 사람의 말이면(답을 못 받았다) 그 말에 답을 쓴다.
         *
         *     새 호출이라 새로 청구한다. 앞의 답은 남고, 대화의 가지는 새 답으로 옮겨 간다. SSE 의 모양은 말 보내기와 같다.
         */
        post: operations["regenerate_api_v1_chat_messages__message_id__regenerate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/messages/{message_id}/reports": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Report Message
         * @description 캐릭터의 답을 신고한다. 그 답과 앞의 말 몇 개를 신고에 굳혀 둔다(운영자는 이것만 본다).
         *     없거나 남의 대화의 말이면 404, 사람의 말이면 422, 이미 신고했으면 409 다.
         */
        post: operations["report_message_api_v1_chat_messages__message_id__reports_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/messages/{message_id}/snapshot": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Draw
         * @description 그 답의 장면 그림을 그리기 시작한다. 홀드가 걸리면 202 이고 그림은 목록에서 받는다.
         */
        post: operations["draw_api_v1_chat_messages__message_id__snapshot_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/models": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Models
         * @description 대화에 고를 수 있는 모델들과 그 값. 회사, 이름표 순서다.
         */
        get: operations["list_models_api_v1_chat_models_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/service/stats/character-starts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Starts
         * @description 캐릭터마다 모든 대화의 수와 최근 RECENT_DAYS 일의 수.
         */
        get: operations["list_starts_api_v1_chat_service_stats_character_starts_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/service/users/{public_id}/withdrawal": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Receive Withdrawal
         * @description 탈퇴한 사람의 대화와 캐릭터의 사본을 지운다. 청구 기록은 대화와 끊어 남긴다.
         */
        post: operations["receive_withdrawal_api_v1_chat_service_users__public_id__withdrawal_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/snapshots": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Kept
         * @description 내 다 그린 그림들. 지운 대화와 볼 수 없는 등급의 것은 뺀다. 최근에 만든 것부터다.
         */
        get: operations["list_kept_api_v1_chat_snapshots_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/snapshots/price": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Price
         * @description 장면 그림 한 장의 값. 가격 목록을 받지 못했고 받아 둔 것도 없으면 503 prices_unavailable 이다.
         */
        get: operations["read_price_api_v1_chat_snapshots_price_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/chat/snapshots/{snapshot_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete Snapshot
         * @description 내 그림 한 장을 지운다. 그리는 중이면 409 snapshot_in_progress, 청구를 정리하는 중이면 409 snapshot_settling.
         */
        delete: operations["delete_snapshot_api_v1_chat_snapshots__snapshot_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Check Health
         * @description 서버 프로세스가 요청을 받을 수 있으면 200 을 돌려준다.
         *
         *     DB 나 다른 서버의 상태는 보지 않는다. 그것까지 보면, DB 가 잠깐 느려졌을 때
         *     관리 도구가 멀쩡한 서버를 죽은 것으로 보고 재시작한다.
         */
        get: operations["check_health_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health/ready": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Check Readiness
         * @description DB 에 3초 안에 닿으면 200, 아니면 503 을 돌려준다.
         *
         *     왜 닿지 않는지는 응답에 싣지 않는다. 오류 문구에는 DB 의 주소와 계정 이름이 들어 있다.
         *     원인은 서버의 로그에 남긴다. 오류의 종류만 적는다.
         */
        get: operations["check_readiness_health_ready_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /**
         * AchievementConditionDocument
         * @description 업적의 받는 조건 하나(docs/architecture/achievements.md 의 "chat"). 종류(kind)마다 쓰는 칸이 다르다.
         *
         *       visited_place    target: 장소       그 장소에 가 본 적이 있다(이 가지에서)
         *       hold_item        target: 물건, count 그 물건을 count 개 이상 가졌다
         *       received_item    target: 물건       상대에게 그 물건을 받은 적이 있다(이 가지에서)
         *       affection_stage  value: 단계의 이름  호감도가 그 단계 이상이다
         *       scene_seen       target: 이벤트 씬   그 이벤트 씬이 나온 적이 있다(이 가지에서)
         *       messages_at_least count            이 가지에서 보낸 말(사람의 말)이 count 개 이상이다
         *     모르는 종류는 맞지 않는 것으로 본다(app/world/achievements.py).
         */
        AchievementConditionDocument: {
            /**
             * Count
             * @default 1
             */
            count: number;
            /** Kind */
            kind: string;
            /** Target */
            target?: string | null;
            /** Value */
            value?: string | null;
        };
        /**
         * AchievementConditionsDocument
         * @description 받는 조건 목록과 맞추는 법(all 은 모두, any 는 하나라도).
         */
        AchievementConditionsDocument: {
            /**
             * Items
             * @default []
             */
            items: components["schemas"]["AchievementConditionDocument"][];
            /**
             * Match
             * @default all
             */
            match: string;
        };
        /**
         * AchievementDocument
         * @description 업적 하나. 제작자가 작품에 단 것이다(스팀의 업적과 같다). 인증 서버의 활동 배지와는 다른 것이다.
         *     판의 차례가 보이는 차례다. hidden 이면 받기 전에는 이름, 받는 법, 그림을 가린다(가리는 것은 보이는 쪽의 일이다).
         */
        AchievementDocument: {
            /**
             * Description
             * @default
             */
            description: string;
            /**
             * Hidden
             * @default false
             */
            hidden: boolean;
            /** Id */
            id: string;
            /** Image Id */
            image_id?: string | null;
            /**
             * Name
             * @default
             */
            name: string;
            /**
             * @default {
             *       "items": [],
             *       "match": "all"
             *     }
             */
            when: components["schemas"]["AchievementConditionsDocument"];
        };
        /**
         * AchievementRate
         * @description 업적 하나를 받은 사람의 수.
         */
        AchievementRate: {
            /** Achievement Id */
            achievement_id: string;
            /** Earned Count */
            earned_count: number;
        };
        /**
         * AchievementRates
         * @description 한 캐릭터의 업적마다 받은 사람의 수와, 그 캐릭터와 대화한 사람의 수. 달성률은 화면이 나눈다.
         *     아무도 받지 않은 업적은 items 에 없다. 업적의 이름과 차례는 캐릭터의 소개(asset 서버)에 있다.
         */
        AchievementRates: {
            /** Items */
            items: components["schemas"]["AchievementRate"][];
            /** Players */
            players: number;
        };
        /**
         * AchievementRecordList
         * @description 한 캐릭터에서 받은 업적들. 받은 차례다.
         */
        AchievementRecordList: {
            /** Items */
            items: components["schemas"]["AchievementRecordOut"][];
        };
        /**
         * AchievementRecordOut
         * @description 받은 업적 하나. achievement_id 는 판의 업적의 id 다. 이름, 받는 법, 그림은 받은 때의 판의 것이다
         *     (숨긴 업적도 받은 사람에게는 보인다).
         */
        AchievementRecordOut: {
            /** Achievement Id */
            achievement_id: string;
            /** Conversation Id */
            conversation_id: string | null;
            /** Description */
            description: string;
            /**
             * Earned At
             * Format: date-time
             */
            earned_at: string;
            /** Image Id */
            image_id: string | null;
            /** Name */
            name: string;
        };
        /**
         * AffectionChangeOut
         * @description 모델의 제안으로 바뀐 호감도(#676). rising 은 올랐는가다. delta 는 바뀐 크기인데,
         *     단계 이름으로 보이는 캐릭터면 null 이다(숫자를 내려보내지 않는다).
         */
        AffectionChangeOut: {
            /** Delta */
            delta: number | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "affection";
            /** Rising */
            rising: boolean;
        };
        /**
         * AffectionDocument
         * @description 캐릭터의 호감도. display 는 number(숫자와 게이지)나 stage(단계 이름과 게이지, 숫자를 내려보내지 않는다)다.
         *     model_step 은 모델이 답 하나에 바꿀 수 있는 크기다(0 이면 바꾸지 못한다, #676).
         */
        AffectionDocument: {
            /** Display */
            display: string;
            /**
             * Model Step
             * @default 3
             */
            model_step: number;
            /**
             * Rules
             * @default []
             */
            rules: components["schemas"]["AffectionRuleDocument"][];
            /** Stages */
            stages: components["schemas"]["StageDocument"][];
            /** Start */
            start: number;
        };
        /**
         * AffectionOut
         * @description 사용자에 대한 상대의 호감도. 보이는 방식(display)은 제작자가 정한다.
         *     number 면 value(0~100)가 실리고, stage 면 value 는 null 이다(숫자를 내려보내지 않는다. 화면의 코드로 숨기지 않는다).
         *     stage 는 지금 단계의 이름, stage_index 는 그 자리(0 부터), stages 는 단계의 수다(게이지를 그린다).
         */
        AffectionOut: {
            /** Display */
            display: string;
            /** Stage */
            stage: string;
            /** Stage Index */
            stage_index: number;
            /** Stages */
            stages: number;
            /** Value */
            value: number | null;
        };
        /**
         * AffectionRuleDocument
         * @description 오르내리는 규칙 하나. on 의 행동을 하면 change 만큼. once 면 그 가지에서 처음 한 번만.
         */
        AffectionRuleDocument: {
            /** Change */
            change: number;
            /** Id */
            id: string;
            on: components["schemas"]["TriggerDocument"];
            /**
             * Once
             * @default false
             */
            once: boolean;
        };
        /**
         * BookmarkOut
         * @description 책갈피 하나. 그 말의 역할과 앞부분(excerpt)을 함께 싣는다(목록에서 어느 말인지 알아보게).
         *     그 자리로 가려면 가지 고르기(PUT /conversations/{id}/branch, message_id)를 부른다.
         *     다른 가지의 말이면 그 가지가 보인다.
         */
        BookmarkOut: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Excerpt */
            excerpt: string;
            /**
             * Message Id
             * Format: uuid
             */
            message_id: string;
            /** Note */
            note: string | null;
            role: components["schemas"]["Role"];
        };
        /**
         * BookmarkWrite
         * @description 책갈피를 달 때 받는 것. 메모는 없어도 된다(비우면 메모가 없다).
         */
        BookmarkWrite: {
            /** Note */
            note?: string | null;
        };
        /**
         * BranchChoice
         * @description 볼 가지. 대안 가운데 하나의 id 다. 그 말 아래에서 가장 나중에 생긴 말이 가지의 끝이 된다.
         */
        BranchChoice: {
            /**
             * Message Id
             * Format: uuid
             */
            message_id: string;
        };
        /**
         * CharacterDocumentOut
         * @description 응답에 싣는 판의 문서. 장르가 늘 있다(사본에 없으면 기본 장르, app/genres.py). 화면이 대화의 테마를 고른다.
         *     제작자 단축어(shortcuts)는 싣지 않는다. 본문은 모델에만 가고, 고르는 목록은 GET /conversations/{id}/shortcuts 다.
         */
        CharacterDocumentOut: {
            /**
             * Achievements
             * @default []
             */
            achievements: components["schemas"]["AchievementDocument"][];
            affection?: components["schemas"]["AffectionDocument"] | null;
            /** Age */
            age: string;
            /**
             * Event Scenes
             * @default []
             */
            event_scenes: components["schemas"]["EventSceneDocument"][];
            /** Format */
            format: number;
            /** Gender */
            gender: string;
            /** Genre */
            genre: string;
            /** Greeting */
            greeting: string;
            /** Image Id */
            image_id: string | null;
            /**
             * Images
             * @default []
             */
            images: components["schemas"]["CodedImageDocument"][];
            /** Intro Html */
            intro_html: string;
            /**
             * Items
             * @default []
             */
            items: components["schemas"]["ItemDocument"][];
            /**
             * Lorebooks
             * @default []
             */
            lorebooks: components["schemas"]["LorebookCopyDocument"][];
            /** Name */
            name: string;
            /**
             * Paths
             * @default []
             */
            paths: components["schemas"]["PathDocument"][];
            /**
             * Places
             * @default []
             */
            places: components["schemas"]["PlaceDocument"][];
            rating: components["schemas"]["Rating"];
            /**
             * References Allowed
             * @default false
             */
            references_allowed: boolean;
            /** Speech Examples */
            speech_examples: string;
            /**
             * Sprites
             * @default []
             */
            sprites: components["schemas"]["SpriteDocument"][];
            /**
             * Start Items
             * @default []
             */
            start_items: components["schemas"]["StartItemDocument"][];
            /** Start Place */
            start_place?: string | null;
            /** Starts */
            starts: components["schemas"]["StartDocument"][];
            /** Tags */
            tags: string[];
        };
        /**
         * CharacterOut
         * @description 대화 하나에 싣는 캐릭터. 가져온 판의 문서까지다.
         */
        CharacterOut: {
            document: components["schemas"]["CharacterDocumentOut"];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            rating: components["schemas"]["Rating"];
            /** Version */
            version: number;
        };
        /**
         * CharacterSummary
         * @description 목록에 싣는 캐릭터. id 는 asset 서버의 캐릭터 id 다.
         */
        CharacterSummary: {
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Image Id */
            image_id: string | null;
            /** Name */
            name: string;
            rating: components["schemas"]["Rating"];
            /** Version */
            version: number;
        };
        /**
         * ClockOut
         * @description 대화 안의 지금 시각. day 는 1 부터(며칠째), hour 는 0~23, minute 는 0~59, time_of_day 는 시간대다.
         */
        ClockOut: {
            /** Day */
            day: number;
            /** Hour */
            hour: number;
            /** Minute */
            minute: number;
            time_of_day: components["schemas"]["TimeOfDay"];
        };
        /**
         * CodedImageDocument
         * @description 그림 목록의 한 줄(F28, asset 의 app/image_codes.py).
         *     mode 는 auto(모델이 고름)나 manual(제작자가 글에 넣음)이다.
         */
        CodedImageDocument: {
            /** Code */
            code: string;
            /**
             * Description
             * @default
             */
            description: string;
            /**
             * Image Id
             * Format: uuid
             */
            image_id: string;
            /**
             * Mode
             * @default auto
             */
            mode: string;
            /**
             * Name
             * @default
             */
            name: string;
        };
        /**
         * ContextMessageOut
         * @description 신고에 굳힌 앞의 말 하나.
         */
        ContextMessageOut: {
            /** Content */
            content: string;
            /** Role */
            role: string;
        };
        /**
         * ConversationCreate
         * @description 대화를 시작할 때 받는 값. 캐릭터와 시작 상황만 고르고 들어간다(2026-10-20). 페르소나와 모델은 지난번 것을 쓴다.
         *
         *     persona_id 는 셋 중 하나다.
         *       - 보내지 않으면: 지난번 대화의 페르소나를 쓴다. 지난번에 없었거나 그 페르소나가 지워졌으면 페르소나 없이 시작한다
         *       - null 을 보내면: 페르소나 없이 시작한다
         *       - id 를 보내면: 그 페르소나다. 없거나 남의 것이면 404 다
         *
         *     model 도 셋 중 하나다.
         *       - 보내지 않으면: 지난번 대화의 모델을 쓴다. 지난번에 없었거나 이 대화에 고를 수 없으면 모델 없이 시작한다
         *       - null 을 보내면: 모델 없이 시작한다. 말을 보내기 전에 고른다
         *       - 이름표를 보내면: 그 모델이다. 이 대화에 고를 수 없으면 422 model_unavailable 이다
         */
        ConversationCreate: {
            /**
             * Character Id
             * Format: uuid
             */
            character_id: string;
            /** Model */
            model?: string | null;
            /** Persona Id */
            persona_id?: string | null;
            /**
             * Start
             * @default 0
             */
            start: number;
        };
        /**
         * ConversationDetail
         * @description 대화 하나. messages 는 지금 보고 있는 가지의 말들이다. 첫 말부터 차례로. 말마다 그 대안들의 id 가 실린다.
         *
         *     generating 이 참이면 답을 쓰는 중이다. 화면이 보내기를 막고, 끝난 뒤 다시 읽는다.
         */
        ConversationDetail: {
            character: components["schemas"]["CharacterOut"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Generating */
            generating: boolean;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Messages */
            messages: components["schemas"]["PathMessageOut"][];
            model: components["schemas"]["ConversationModelOut"] | null;
            persona: components["schemas"]["PersonaOut"] | null;
            /** References Enabled */
            references_enabled: boolean;
            start: components["schemas"]["StartOut"];
            state: components["schemas"]["StateOut"];
            /** Title */
            title: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * ConversationModelOut
         * @description 대화에 싣는 모델. usable 이 거짓이면 이 대화에 더는 고를 수 없는 모델이다
         *     (꺼졌다, 은퇴했다, 성인 등급의 대화에 쓸 수 없게 됐다).
         *
         *     화면이 "모델을 다시 골라 주세요"를 보인다. 서버는 몰래 다른 모델로 바꾸지 않는다.
         */
        ConversationModelOut: {
            /** Display Name */
            display_name: string;
            grade: components["schemas"]["Grade"];
            /** Retires On */
            retires_on: string | null;
            /** Slug */
            slug: string;
            /** Usable */
            usable: boolean;
            /** Vendor */
            vendor: string;
        };
        /**
         * ConversationPage
         * @description 목록의 한 쪽과 전체 개수. 게임 서버의 GET /tables 와 같은 모양이다(#593).
         */
        ConversationPage: {
            /** Items */
            items: components["schemas"]["ConversationSummary"][];
            /** Total */
            total: number;
        };
        /**
         * ConversationSummary
         * @description 목록의 한 줄.
         */
        ConversationSummary: {
            character: components["schemas"]["CharacterSummary"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            model: components["schemas"]["ConversationModelOut"] | null;
            /** Title */
            title: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * EventSceneDocument
         * @description 이벤트 씬 하나. collectible 이면 해금 대상이다. description 은 그 답을 쓸 때 모델이 읽는 장면의 설명이다.
         */
        EventSceneDocument: {
            /**
             * Collectible
             * @default true
             */
            collectible: boolean;
            /**
             * Description
             * @default
             */
            description: string;
            /** Id */
            id: string;
            /**
             * Image Id
             * Format: uuid
             */
            image_id: string;
            /** Title */
            title: string;
            when: components["schemas"]["SceneConditionDocument"];
        };
        /**
         * GiftChangeOut
         * @description 모델의 제안으로 상대에게 받은 물건(판의 물건 id). 소지품에 하나 더해졌다.
         */
        GiftChangeOut: {
            /** Item */
            item: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "gift";
        };
        /**
         * GiveAction
         * @description 소지품의 물건을 상대에게 건넨다. 하나 줄고, 옷이면 상대가 입는다.
         *     words 는 덧붙이는 한마디다(없으면 행동만). 행동과 말을 한 턴에 붙이고 반응을 한 번 받는다.
         */
        GiveAction: {
            /** Item */
            item: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "give";
            /** Words */
            words?: string | null;
        };
        /**
         * Grade
         * @description 보이는 분류. 목록을 묶어 보이는 데만 쓴다. 값은 모델마다 모델 목록의 파일에 적는다.
         * @enum {string}
         */
        Grade: "basic" | "standard" | "premium";
        /** HealthResponse */
        HealthResponse: {
            /** Status */
            status: string;
        };
        /**
         * HoldingOut
         * @description 가진 물건 하나와 그 수.
         */
        HoldingOut: {
            /** Count */
            count: number;
            /** Item */
            item: string;
        };
        /** InputError */
        InputError: {
            /** @description 무엇이 잘못됐는가. 화면에 그대로 보여 줄 수 있는 문장이다 */
            detail: string;
            /** @description 칸의 이름(점으로 이은 경로)마다 틀린 까닭들이다 */
            errors: {
                [key: string]: string[];
            };
        };
        /**
         * ItemDocument
         * @description 물건 하나. kind 는 thing 이나 clothing(건네면 상대의 차림에 들어간다)이다. 모르는 종류도 받아 둔다.
         *     consumable 이면 쓰면 하나 없어진다. giftable 이면 상대가 사용자에게 줄 수 있다(모델이 제안한다, #676).
         */
        ItemDocument: {
            /**
             * Consumable
             * @default false
             */
            consumable: boolean;
            /** Description */
            description: string;
            /**
             * Giftable
             * @default false
             */
            giftable: boolean;
            /** Id */
            id: string;
            /** Image Id */
            image_id: string | null;
            /** Kind */
            kind: string;
            /** Name */
            name: string;
        };
        /**
         * KeptSnapshotOut
         * @description 내 다 그린 장면 그림 한 장(갤러리). conversation_title 은 그 대화의 제목, work_name 은 캐릭터의 이름이다.
         *     message_id 는 그린 답이다(지웠으면 null). 그림은 asset 서버의 주소로 받는다(주인만).
         */
        KeptSnapshotOut: {
            /**
             * Conversation Id
             * Format: uuid
             */
            conversation_id: string;
            /** Conversation Title */
            conversation_title: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /**
             * Image Id
             * Format: uuid
             */
            image_id: string;
            /** Message Id */
            message_id: string | null;
            /** Work Name */
            work_name: string;
        };
        /**
         * KeptSnapshotPage
         * @description 목록의 한 쪽과 전체 개수. 대화 목록과 같은 모양이다.
         */
        KeptSnapshotPage: {
            /** Items */
            items: components["schemas"]["KeptSnapshotOut"][];
            /** Total */
            total: number;
        };
        /**
         * LoreEntryDocument
         * @description 로어북의 항목 하나. constant 면 늘 모델에 간다. 아니면 최근 말에 keywords 가운데 하나가 나올 때 간다
         *     (conversation_core/lorebook.py). kind 는 종류(person, place …)다. 모르는 종류도 받아 둔다.
         */
        LoreEntryDocument: {
            /**
             * Constant
             * @default false
             */
            constant: boolean;
            /** Content */
            content: string;
            /** Id */
            id: string;
            /**
             * Keywords
             * @default []
             */
            keywords: string[];
            /**
             * Kind
             * @default other
             */
            kind: string;
            /** Name */
            name: string;
        };
        /**
         * LorebookCopyDocument
         * @description 캐릭터의 판에 복사된 로어북 하나. id 와 version 은 asset 의 로어북과 그 판의 번호다.
         */
        LorebookCopyDocument: {
            /**
             * Entries
             * @default []
             */
            entries: components["schemas"]["LoreEntryDocument"][];
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Name */
            name: string;
            /** Version */
            version: number;
        };
        /**
         * MeResponse
         * @description 토큰의 주인.
         */
        MeResponse: {
            /**
             * User Id
             * Format: uuid
             */
            user_id: string;
        };
        /**
         * MessageCreate
         * @description 보내는 말.
         */
        MessageCreate: {
            /** Content */
            content: string;
            /** Edit Of */
            edit_of?: string | null;
        };
        /**
         * MessageEdit
         * @description 캐릭터의 말을 고친 글.
         */
        MessageEdit: {
            /** Content */
            content: string;
        };
        /**
         * MessageOut
         * @description 말 하나.
         */
        MessageOut: {
            /**
             * Changes
             * @default []
             */
            changes: (components["schemas"]["AffectionChangeOut"] | components["schemas"]["GiftChangeOut"] | components["schemas"]["MoveChangeOut"])[];
            /** Content */
            content: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Edited
             * @default false
             */
            edited: boolean;
            /** Event Scene */
            event_scene?: string | null;
            /** Expression */
            expression?: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Parent Id */
            parent_id: string | null;
            /** Role */
            role: string;
            /** Status */
            status: string;
            /**
             * Suggestions
             * @default []
             */
            suggestions: string[];
        };
        /**
         * ModelChoice
         * @description 대화의 모델을 바꿀 때 받는 값.
         */
        ModelChoice: {
            /** Model */
            model: string;
        };
        /**
         * ModelList
         * @description 고를 수 있는 모델들. 회사, 이름표 순서다. free 는 결제 서버 없이 도는 서버라 값이 없다는 뜻이다.
         */
        ModelList: {
            /** Free */
            free: boolean;
            /** Items */
            items: components["schemas"]["ModelOut"][];
        };
        /**
         * ModelOut
         * @description 고를 수 있는 모델 하나와 말 한 번의 값.
         *
         *     credits 는 결제 서버가 정한 값(글자, "30")이다. 결제 서버 없이 도는 서버면 credits 와 tier 가 null 이다.
         *     tier 가 premium 이면 골드(유료 크레딧)로만 낸다. grade 는 화면의 묶음(basic, standard, premium)이다.
         */
        ModelOut: {
            /** Allows Adult */
            allows_adult: boolean;
            /** Credits */
            credits: string | null;
            /** Display Name */
            display_name: string;
            grade: components["schemas"]["Grade"];
            next: components["schemas"]["NextPriceOut"] | null;
            /** Promo */
            promo: boolean;
            /** Retires On */
            retires_on: string | null;
            /** Slug */
            slug: string;
            tier: components["schemas"]["Tier"] | null;
            /** Vendor */
            vendor: string;
        };
        /**
         * MoveAction
         * @description 지도에서 장소를 골라 간다. 지금 있는 곳과 길로 바로 이어진 곳만 된다.
         */
        MoveAction: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "move";
            /** Place */
            place: string;
        };
        /**
         * MoveChangeOut
         * @description 모델의 제안으로 함께 간 장소(판의 장소 id)와 걸린 시간(분).
         */
        MoveChangeOut: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "move";
            /** Minutes */
            minutes: number;
            /** Place */
            place: string;
        };
        /**
         * MyAchievementOut
         * @description 내가 받은 업적 하나(GET /achievements/mine). 이름, 받는 법, 그림은 받은 때의 판의 것이다(숨긴 업적도 보인다).
         *     character_name 은 내가 가져온 그 캐릭터의 마지막 판의 이름이다. 가져온 판이 없으면 null 이다.
         */
        MyAchievementOut: {
            /** Achievement Id */
            achievement_id: string;
            /**
             * Character Id
             * Format: uuid
             */
            character_id: string;
            /** Character Name */
            character_name: string | null;
            /** Conversation Id */
            conversation_id: string | null;
            /** Description */
            description: string;
            /**
             * Earned At
             * Format: date-time
             */
            earned_at: string;
            /** Image Id */
            image_id: string | null;
            /** Name */
            name: string;
        };
        /**
         * MyAchievementPage
         * @description 내가 받은 업적의 한 쪽. 받은 때가 늦은 것부터다. total 은 모든 캐릭터에서 받은 수다.
         */
        MyAchievementPage: {
            /** Items */
            items: components["schemas"]["MyAchievementOut"][];
            /** Total */
            total: number;
        };
        /**
         * NextPriceOut
         * @description 예약된 값의 바뀜. credits 가 null 이면 effective_at 부터 팔지 않는다.
         */
        NextPriceOut: {
            /** Credits */
            credits: string | null;
            /**
             * Effective At
             * Format: date-time
             */
            effective_at: string;
            /** Promo */
            promo: boolean;
            tier: components["schemas"]["Tier"] | null;
        };
        /**
         * NoteOut
         * @description 메모 하나. source 는 누가 썼는가(user, summary)다. pending 이면 요약의 제안이고 받아들이기 전이다
         *     (모델에 가지 않는다. 화면은 받아들이기와 버리기를 보인다). accepted_at 은 제안을 받아들인 시각이다.
         */
        NoteOut: {
            /** Accepted At */
            accepted_at: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Pending */
            pending: boolean;
            source: components["schemas"]["NoteSource"];
            /** Text */
            text: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * NoteSource
         * @description 메모를 누가 썼는가.
         * @enum {string}
         */
        NoteSource: "user" | "summary";
        /**
         * NoteWrite
         * @description 메모를 쓰거나 고칠 때 받는 글.
         */
        NoteWrite: {
            /** Text */
            text: string;
        };
        /**
         * OutcomeInput
         * @description 신고의 처리. reason 은 감사 기록의 사유다. 캐릭터를 숨기는 것은 asset 의 운영자 API 로 따로 한다.
         */
        OutcomeInput: {
            outcome: components["schemas"]["ReportOutcome"];
            /** Reason */
            reason: string;
        };
        /**
         * PathDocument
         * @description 두 장소(a, b) 사이의 길. 양쪽으로 다닌다. minutes 는 걸리는 시간(분)이다.
         */
        PathDocument: {
            /** A */
            a: string;
            /** B */
            b: string;
            /** Minutes */
            minutes: number;
        };
        /**
         * PathMessageOut
         * @description 지금 가지의 말 하나와 그 대안들. alternatives 는 같은 부모 아래의 말들의 id 다(먼저 생긴 것부터, 이 말도 든다).
         *
         *     화면이 "< 2/3 >" 를 그리고, 다른 대안을 고르면 PUT /conversations/{id}/branch 로 그 가지를 본다.
         */
        PathMessageOut: {
            /** Alternatives */
            alternatives: string[];
            /**
             * Changes
             * @default []
             */
            changes: (components["schemas"]["AffectionChangeOut"] | components["schemas"]["GiftChangeOut"] | components["schemas"]["MoveChangeOut"])[];
            /** Content */
            content: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Edited
             * @default false
             */
            edited: boolean;
            /** Event Scene */
            event_scene?: string | null;
            /** Expression */
            expression?: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Parent Id */
            parent_id: string | null;
            /** Role */
            role: string;
            /** Status */
            status: string;
            /**
             * Suggestions
             * @default []
             */
            suggestions: string[];
        };
        /**
         * PersonaOut
         * @description 대화에 가져온 페르소나의 사본. id 는 asset 서버의 페르소나 id 다.
         */
        PersonaOut: {
            /** Age */
            age: string;
            /** Description */
            description: string;
            /** Form Of Address */
            form_of_address: string;
            /** Gender */
            gender: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Image Id */
            image_id: string | null;
            /** Name */
            name: string;
            /** Personality */
            personality: string;
            /** Revision */
            revision: number;
            /** Speech Examples */
            speech_examples: string;
        };
        /**
         * PlaceDocument
         * @description 장소 하나. id 는 캐릭터 안에서 고유하다. 그림(image_id)은 그 장소의 기본 배경이다.
         *     backgrounds 는 시간대(dawn, morning, day, evening, night)마다의 배경이다.
         *     모르는 시간대도 받아 둔다(쓰이지 않을 뿐이다).
         */
        PlaceDocument: {
            /**
             * Backgrounds
             * @default {}
             */
            backgrounds: {
                [key: string]: string;
            };
            /** Description */
            description: string;
            /** Id */
            id: string;
            /** Image Id */
            image_id: string | null;
            /** Name */
            name: string;
        };
        /**
         * Rating
         * @description 이용 등급. asset 서버, 게임 서버와 같은 값이다.
         * @enum {string}
         */
        Rating: "all" | "adult";
        /**
         * ReferencesChoice
         * @description 대화의 참고 자료(SRD 5.1, 위키백과)를 켜고 끌 때 받는 값(#1338).
         */
        ReferencesChoice: {
            /** Enabled */
            enabled: boolean;
        };
        /**
         * ReferencesOut
         * @description 대화의 참고 자료를 켰는가. 켤 수 있는지는 판의 사본(character.document.references_allowed)이 정한다.
         */
        ReferencesOut: {
            /** Enabled */
            enabled: boolean;
        };
        /**
         * ReportCreate
         * @description 신고할 때 받는 값. 사유가 other 면 설명이 있어야 한다(asset 의 신고와 같다).
         */
        ReportCreate: {
            /**
             * Description
             * @default
             */
            description: string;
            reason: components["schemas"]["ReportReason"];
        };
        /**
         * ReportCreated
         * @description 접수한 신고.
         */
        ReportCreated: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
        };
        /**
         * ReportDetailOut
         * @description 신고 하나와 굳힌 글. 볼 때마다 감사 기록에 남는다.
         */
        ReportDetailOut: {
            /**
             * Character Id
             * Format: uuid
             */
            character_id: string;
            /** Character Name */
            character_name: string;
            /** Character Version */
            character_version: number;
            /** Content */
            content: string;
            /** Context */
            context: components["schemas"]["ContextMessageOut"][];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Description */
            description: string;
            /** Handled At */
            handled_at: string | null;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Model Slug */
            model_slug: string | null;
            outcome: components["schemas"]["ReportOutcome"] | null;
            reason: components["schemas"]["ReportReason"];
        };
        /**
         * ReportOutcome
         * @description 처리의 결과. 받아들였다, 받아들이지 않았다. 캐릭터를 숨기는 것은 asset 의 운영자 API 다.
         * @enum {string}
         */
        ReportOutcome: "actioned" | "dismissed";
        /**
         * ReportPage
         * @description 열린 신고의 한 쪽과 전체 수.
         */
        ReportPage: {
            /** Items */
            items: components["schemas"]["ReportSummaryOut"][];
            /** Total */
            total: number;
        };
        /**
         * ReportReason
         * @description 신고의 사유. asset 의 캐릭터 신고와 같다. minor 는 운영자의 목록에서 가장 먼저 보인다.
         * @enum {string}
         */
        ReportReason: "spam" | "abuse" | "sexual" | "minor" | "illegal" | "other";
        /**
         * ReportSummaryOut
         * @description 열린 신고의 한 줄. 대화의 글은 싣지 않는다(열어 볼 때 감사 기록과 함께 준다). 신고한 사람의 id 도 없다.
         */
        ReportSummaryOut: {
            /**
             * Character Id
             * Format: uuid
             */
            character_id: string;
            /** Character Name */
            character_name: string;
            /** Character Version */
            character_version: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Model Slug */
            model_slug: string | null;
            reason: components["schemas"]["ReportReason"];
        };
        /**
         * Role
         * @description 누가 한 말인가. action 은 사람이 한 행동(지도에서 이동, 물건 쓰기, 건네기)이다.
         *     행동 말은 서버가 쓴 글이고, 그 뒤의 상태가 app/world 의 message_states 에 있다.
         * @enum {string}
         */
        Role: "user" | "assistant" | "action";
        /**
         * SceneConditionDocument
         * @description 이벤트 씬이 나오는 조건. kind 는 reach_place(장소의 id), give_item(물건의 id), affection_stage(단계의 이름)다.
         *     모르는 종류도 받아 둔다(맞는 일이 없을 뿐이다).
         */
        SceneConditionDocument: {
            /** Kind */
            kind: string;
            /** Target */
            target: string;
        };
        /**
         * ShortcutDocument
         * @description 단축어 하나(제작자의 것이든 내 것이든). 길이와 이름의 모양은 asset 서버가 지킨다.
         *     여기서는 검사하지 않는다(판의 사본을 읽지 못하게 되면 대화 전체를 못 쓴다). 붙일 때 자른다(app/shortcuts/calls.py).
         */
        ShortcutDocument: {
            /** Body */
            body: string;
            /**
             * Description
             * @default
             */
            description: string;
            /** Name */
            name: string;
        };
        /**
         * ShortcutOut
         * @description 고를 수 있는 단축어 하나.
         */
        ShortcutOut: {
            /** Description */
            description: string;
            /** Name */
            name: string;
            source: components["schemas"]["ShortcutSource"];
        };
        /**
         * ShortcutSource
         * @description 단축어가 어디의 것인가. work 는 캐릭터의 판(제작자), mine 은 내 단축어다.
         * @enum {string}
         */
        ShortcutSource: "work" | "mine";
        /**
         * SnapshotOut
         * @description 장면 그림 한 장. 실패했으면 code 에 까닭이 있다(refused, credit_short …).
         */
        SnapshotOut: {
            /** Code */
            code: string | null;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Id
             * Format: uuid
             */
            id: string;
            /** Image Id */
            image_id: string | null;
            /** Message Id */
            message_id: string | null;
            status: components["schemas"]["SnapshotStatus"];
        };
        /**
         * SnapshotPriceOut
         * @description 장면 그림 한 장의 값. available 이 거짓이면 지금은 그릴 수 없다(단추를 숨긴다).
         *     credits 는 결제 서버가 정한 값(글자, "160")이다. 결제 서버 없이 도는 서버면 credits 와 tier 가 null 이다.
         *     tier 가 premium 이면 골드(유료 크레딧)로만 낸다. promo 면 행사가다.
         */
        SnapshotPriceOut: {
            /** Available */
            available: boolean;
            /** Credits */
            credits?: string | null;
            /**
             * Promo
             * @default false
             */
            promo: boolean;
            tier?: components["schemas"]["Tier"] | null;
        };
        /**
         * SnapshotStatus
         * @description 화면에 보이는 상태. drawing 이면 그리는 중이다(다시 읽는다).
         * @enum {string}
         */
        SnapshotStatus: "drawing" | "ready" | "failed";
        /**
         * SpriteDocument
         * @description 캐릭터 그림 하나(배경이 투명한 서 있는 그림). expression 은 표정(빈 글이면 기본),
         *     outfit 은 이 그림의 차림인 옷(물건의 id, 없으면 처음 차림)이다.
         */
        SpriteDocument: {
            /**
             * Expression
             * @default
             */
            expression: string;
            /** Id */
            id: string;
            /**
             * Image Id
             * Format: uuid
             */
            image_id: string;
            /** Outfit */
            outfit?: string | null;
        };
        /**
         * StageDocument
         * @description 호감도의 단계 하나. at 이상이면 이 단계다.
         */
        StageDocument: {
            /** At */
            at: number;
            /** Name */
            name: string;
        };
        /**
         * StartDocument
         * @description 시작 상황 하나. 제목은 목록에, 상황은 모델에 간다. hour 는 시작하는 시각(몇 시, 0~23)이다.
         */
        StartDocument: {
            /**
             * Hour
             * @default 12
             */
            hour: number;
            /** Situation */
            situation: string;
            /** Title */
            title: string;
        };
        /**
         * StartItemDocument
         * @description 사용자가 처음에 가진 물건(item 은 물건의 id)과 그 수.
         */
        StartItemDocument: {
            /** Count */
            count: number;
            /** Item */
            item: string;
        };
        /**
         * StartOut
         * @description 고른 시작 상황. hour 는 대화가 시작한 시각(1일째 몇 시)이다.
         */
        StartOut: {
            /** Hour */
            hour: number;
            /** Situation */
            situation: string;
            /** Title */
            title: string;
        };
        /**
         * StateOut
         * @description 지금 보고 있는 가지의 끝의 상태. place 는 지금 있는 장소(지도가 없으면 null),
         *     minutes 는 대화를 시작한 뒤 흐른 시간(분), visited 는 가 본 장소들이다(화면이 안개를 그린다).
         *     outfit 은 상대가 입은 옷들이다.
         */
        StateOut: {
            affection: components["schemas"]["AffectionOut"] | null;
            /** Background */
            background: string | null;
            clock: components["schemas"]["ClockOut"];
            /** Inventory */
            inventory: components["schemas"]["HoldingOut"][];
            /** Minutes */
            minutes: number;
            /** Outfit */
            outfit: string[];
            /** Place */
            place: string | null;
            /** Sprite */
            sprite: string | null;
            /** Visited */
            visited: string[];
        };
        /**
         * SummaryOut
         * @description 지금 가지의 요약(읽기만). covered_up_to 는 요약한 마지막 말의 id 다(첫 말부터 그 말까지를 요약했다).
         */
        SummaryOut: {
            /**
             * Covered Up To
             * Format: uuid
             */
            covered_up_to: string;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Text */
            text: string;
        };
        /**
         * Tier
         * @description 결제 서버 가격표의 등급. 결제에 쓰는 등급은 이것이 기준이다(model-pricing-plan 9-1).
         *
         *     결제 서버가 모르는 등급을 보내면 목록 전체를 읽지 못한다(503).
         *     그래서 결제 서버는 부르는 서버들이 등급을 안 뒤에 그 줄을 넣는다.
         * @enum {string}
         */
        Tier: "basic" | "standard" | "premium";
        /**
         * TimeOfDay
         * @description 하루의 어느 때. 배경을 고르고, 모델이 밝기와 분위기를 맞춘다. asset 서버의 TimeOfDay 와 같은 이름이다.
         * @enum {string}
         */
        TimeOfDay: "dawn" | "morning" | "day" | "evening" | "night";
        /**
         * TranscriptFormat
         * @description 기록의 형식.
         * @enum {string}
         */
        TranscriptFormat: "md" | "html" | "txt";
        /**
         * TriggerDocument
         * @description 호감도를 바꾸는 행동. kind 는 give_item, reach_place, use_item 이다.
         *     모르는 종류도 받아 둔다(맞는 행동이 없을 뿐이다).
         */
        TriggerDocument: {
            /** Kind */
            kind: string;
            /** Target */
            target: string;
        };
        /**
         * UnlockOut
         * @description 연 이벤트 씬 하나. character_id 는 asset 서버의 캐릭터 id 다.
         */
        UnlockOut: {
            /**
             * Character Id
             * Format: uuid
             */
            character_id: string;
            /** Scene Id */
            scene_id: string;
            /**
             * Unlocked At
             * Format: date-time
             */
            unlocked_at: string;
        };
        /**
         * UnlockPage
         * @description 목록의 한 쪽과 전체 개수. 대화 목록과 같은 모양이다.
         */
        UnlockPage: {
            /** Items */
            items: components["schemas"]["UnlockOut"][];
            /** Total */
            total: number;
        };
        /**
         * UseAction
         * @description 소지품의 물건을 쓴다. 쓰면 없어지는 물건이면 하나 준다.
         */
        UseAction: {
            /** Item */
            item: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "use";
        };
        /**
         * WaitAction
         * @description 시간을 보낸다. 다음 시간대가 시작하는 시각까지 흐른다(밤이면 다음 날 새벽). 지도가 없어도 된다.
         */
        WaitAction: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "wait";
        };
        /**
         * WithdrawalResult
         * @description 답. 지운 것이 없어도(이미 지웠다, 이 서버에 그 사람의 것이 없다) 같다. 인증 서버는 이것을 보고 그만 보낸다.
         */
        WithdrawalResult: {
            /**
             * Status
             * @default processed
             * @constant
             */
            status: "processed";
        };
        /**
         * WorkStarts
         * @description 캐릭터 하나(asset 서버의 id)의 대화 시작 수. recent 는 최근 recent_days 일 동안의 수다.
         */
        WorkStarts: {
            /** Recent */
            recent: number;
            /** Total */
            total: number;
            /**
             * Work Id
             * Format: uuid
             */
            work_id: string;
        };
        /**
         * WorkStartsList
         * @description 한 번이라도 대화을 시작한 캐릭터 모두. 시작한 적이 없는 것은 빠진다.
         */
        WorkStartsList: {
            /** Items */
            items: components["schemas"]["WorkStarts"][];
            /** Recent Days */
            recent_days: number;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    list_achievements_api_v1_chat_achievements_get: {
        parameters: {
            query: {
                /** @description asset 서버의 캐릭터 id */
                character_id: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AchievementRecordList"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_mine_api_v1_chat_achievements_mine_get: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MyAchievementPage"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    read_rates_api_v1_chat_achievements_rates_get: {
        parameters: {
            query: {
                /** @description asset 서버의 캐릭터 id */
                character_id: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AchievementRates"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_reports_api_v1_chat_admin_message_reports_get: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportPage"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    read_report_api_v1_chat_admin_message_reports__report_id__get: {
        parameters: {
            query: {
                reason: string;
            };
            header?: never;
            path: {
                report_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportDetailOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    handle_report_api_v1_chat_admin_message_reports__report_id__outcome_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                report_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["OutcomeInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_conversations_api_v1_chat_conversations_get: {
        parameters: {
            query?: {
                /** @description asset 서버의 캐릭터 id. 주면 그 캐릭터의 대화만 */
                character_id?: string | null;
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationPage"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    start_conversation_api_v1_chat_conversations_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ConversationCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationDetail"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    read_conversation_api_v1_chat_conversations__conversation_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationDetail"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    delete_conversation_api_v1_chat_conversations__conversation_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    act_api_v1_chat_conversations__conversation_id__actions_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MoveAction"] | components["schemas"]["UseAction"] | components["schemas"]["GiveAction"] | components["schemas"]["WaitAction"];
            };
        };
        responses: {
            /** @description SSE. app/turns/schemas.py 의 메시지들 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": unknown;
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_bookmarks_api_v1_chat_conversations__conversation_id__bookmarks_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BookmarkOut"][];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    put_bookmark_api_v1_chat_conversations__conversation_id__bookmarks__message_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
                message_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BookmarkWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BookmarkOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    remove_bookmark_api_v1_chat_conversations__conversation_id__bookmarks__message_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
                message_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    choose_branch_api_v1_chat_conversations__conversation_id__branch_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BranchChoice"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationDetail"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    send_message_api_v1_chat_conversations__conversation_id__messages_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MessageCreate"];
            };
        };
        responses: {
            /** @description SSE. app/turns/schemas.py 의 메시지들 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": unknown;
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    change_model_api_v1_chat_conversations__conversation_id__model_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ModelChoice"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConversationModelOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_notes_api_v1_chat_conversations__conversation_id__notes_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NoteOut"][];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    add_note_api_v1_chat_conversations__conversation_id__notes_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NoteWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NoteOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    delete_note_api_v1_chat_conversations__conversation_id__notes__note_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
                note_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    edit_note_api_v1_chat_conversations__conversation_id__notes__note_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
                note_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NoteWrite"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NoteOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    accept_note_api_v1_chat_conversations__conversation_id__notes__note_id__accept_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
                note_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NoteOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    change_references_api_v1_chat_conversations__conversation_id__references_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReferencesChoice"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReferencesOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_shortcuts_api_v1_chat_conversations__conversation_id__shortcuts_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ShortcutOut"][];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_snapshots_api_v1_chat_conversations__conversation_id__snapshots_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SnapshotOut"][];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    read_summary_api_v1_chat_conversations__conversation_id__summary_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SummaryOut"] | null;
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    download_transcript_api_v1_chat_conversations__conversation_id__transcript_get: {
        parameters: {
            query?: {
                format?: components["schemas"]["TranscriptFormat"];
            };
            header?: never;
            path: {
                conversation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/html": unknown;
                    "text/markdown": unknown;
                    "text/plain": unknown;
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_unlocks_api_v1_chat_gallery_get: {
        parameters: {
            query?: {
                /** @description asset 서버의 캐릭터 id. 주면 그 캐릭터의 것만 */
                character_id?: string | null;
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UnlockPage"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    stop_generation_api_v1_chat_generations__generation_id__stop_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                generation_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    read_me_api_v1_chat_me_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MeResponse"];
                };
            };
        };
    };
    edit_message_api_v1_chat_messages__message_id__patch: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                message_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MessageEdit"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MessageOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    continue_message_api_v1_chat_messages__message_id__continue_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                message_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description SSE. app/turns/schemas.py 의 메시지들 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": unknown;
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    regenerate_api_v1_chat_messages__message_id__regenerate_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                message_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description SSE. app/turns/schemas.py 의 메시지들 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/event-stream": unknown;
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    report_message_api_v1_chat_messages__message_id__reports_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                message_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportCreate"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportCreated"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    draw_api_v1_chat_messages__message_id__snapshot_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                message_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SnapshotOut"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_models_api_v1_chat_models_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ModelList"];
                };
            };
        };
    };
    list_starts_api_v1_chat_service_stats_character_starts_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["WorkStartsList"];
                };
            };
        };
    };
    receive_withdrawal_api_v1_chat_service_users__public_id__withdrawal_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                public_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["WithdrawalResult"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    list_kept_api_v1_chat_snapshots_get: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KeptSnapshotPage"];
                };
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    read_price_api_v1_chat_snapshots_price_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SnapshotPriceOut"];
                };
            };
        };
    };
    delete_snapshot_api_v1_chat_snapshots__snapshot_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                snapshot_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description 입력이 틀렸다 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InputError"];
                };
            };
        };
    };
    check_health_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
    check_readiness_health_ready_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
}
