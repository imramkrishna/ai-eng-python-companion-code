from streamlit.testing.v1 import AppTest

at = AppTest.from_file("atlas_console.py", default_timeout=20).run()
print(at.title[0].value, "|", at.dataframe[0].value.to_dict("records"))
print("failed metric:", at.metric[0].value)
at.text_input(key="question").input("How often must keys be rotated?")
at.button[0].click().run()
print("answer:", at.markdown[-1].value[:70], "...")
