from locust import HttpUser, task, between


class CommentUser(HttpUser):
    wait_time = between(0.1, 0.3)

    @task(3)
    def list_comments(self):
        self.client.get("/api/comments?object_id=post1&page=1")

    @task(1)
    def add_comment(self):
        self.client.post(
            "/api/comments",
            json={
                "object_id": "post1",
                "author": "LoadTest",
                "text": "Тестовий коментар під навантаженням",
            },
        )