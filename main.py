from agent.agent import react_agent

def main():
    print("\n====================================")
    print(" 🤖 JOB APPLICANT REACT AGENT ")
    print("====================================\n")

    print("Example Prompt:")
    print("Data Scientist jobs in Bangalore with Python, SQL, and Machine Learning skills with 3-5 years experience and 7-10 LPA CTC\n")

    user_prompt = input("Enter your job search prompt:\n> ")

    if not user_prompt.strip():
        print("\n❌ Prompt cannot be empty.")
        return

    try:
        react_agent(user_prompt)
    except Exception as e:
        print("\n⚠️ Something went wrong:")
        print(e)

if __name__ == "__main__":
    main()
