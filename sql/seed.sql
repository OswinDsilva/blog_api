INSERT INTO users (username, email, password_hash) VALUES
('alice', 'alice@example.com', 'temp_hash_1'),
('bob', 'bob@example.com', 'temp_hash_2');

INSERT INTO posts (user_id, title, content) VALUES
(1, 'First Post', 'This is Alice''s first post'),
(1, 'Second Post', 'Alice writes again'),
(2, 'Bob''s Post', 'Bob shares his thoughts');