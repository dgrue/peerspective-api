import argparse

from server.auth.tokens import mint_handoff_code
from sqlalchemy.orm import Session
from server.db.session import get_session
from server.db.models import Student
from server import settings

def run(
	session: Session, 
	student_email: str
):
	student = session.get(Student, student_email)
	if not student:
		raise ValueError(f"""
			Cannot find student with email `{student_email}`
		""")
	return f"{settings.PSP_WEB_HOST}/app/auth/callback?code={mint_handoff_code(student_email.lower())}"

def main():
	parser = argparse.ArgumentParser()
	parser.add_argument("student_email")
	args = parser.parse_args()

	student_email: str = args.student_email
	session_generator = get_session()

	print(run(next(session_generator), student_email))

if __name__ == "__main__":
	main()