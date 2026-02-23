import multiprocessing

from pexpect import spawn, EOF

def test_chat_graceful_exit():
    """
    Spawns the chat script in a pseudo-terminal and verifies
    it handles the 'quit' command gracefully without crashing.
    """
    child = spawn('conda run -n cloud-lens-312 python chat.py', encoding='utf-8')
    child.expect(r"\[Engineer\]> ")
    child.sendline("quit")
    
    try:
        child.expect(EOF)
        output = child.before
        assert "Disconnecting from Cloud-Lens" in output
        print("Chat loop exited successfully on command.")
    except Exception as e:
        print(f"Chat test failed: {e}")
        print(f"Output before failure: {child.before}")
        raise

if __name__ == "__main__":
    test_chat_graceful_exit()
