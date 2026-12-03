SELECT JSON_OBJECT(
    'pages', JSON_QUERY((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'id', page.id, 'name', page.name, 'slug', page.slug,
            'book_id', page.book_id, 'chapter_id', page.chapter_id,
            'text', data.text, 'revision_count', data.revision_count,
            'editor', data.editor, 'markdown', data.markdown, 'html', data.html
        ) ORDER BY page.id)
        FROM entities AS page
        JOIN entity_page_data AS data ON data.page_id = page.id
        JOIN entities AS book ON book.id = page.book_id AND book.type = 'book'
        WHERE page.type = 'page' AND book.slug = 'migration-lab' AND page.deleted_at IS NULL
    ), '$'),
    'shelf_books', JSON_QUERY((
        SELECT JSON_ARRAYAGG(JSON_ARRAY(link.bookshelf_id, link.book_id))
        FROM bookshelves_books AS link
        JOIN entities AS book ON book.id = link.book_id AND book.type = 'book'
        WHERE book.slug = 'migration-lab'
    ), '$'),
    'revisions', JSON_QUERY((
        SELECT JSON_ARRAYAGG(JSON_OBJECT(
            'page_id', revision.page_id, 'type', revision.type,
            'number', revision.revision_number, 'summary', revision.summary
        ) ORDER BY revision.id)
        FROM page_revisions AS revision
        JOIN entities AS page ON page.id = revision.page_id AND page.type = 'page'
        JOIN entities AS book ON book.id = page.book_id AND book.type = 'book'
        WHERE book.slug = 'migration-lab'
    ), '$'),
    'attachments', JSON_QUERY((
        SELECT JSON_ARRAYAGG(JSON_OBJECT('id', attachment.id, 'page_id', attachment.uploaded_to))
        FROM attachments AS attachment
        JOIN entities AS page ON page.id = attachment.uploaded_to AND page.type = 'page'
        JOIN entities AS book ON book.id = page.book_id AND book.type = 'book'
        WHERE book.slug = 'migration-lab'
    ), '$')
);
