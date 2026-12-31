import jiwer
NEGATIONS = ["지마", "마세요", "안돼", "안되", "안됩", "금지"]



def cer(correct, heard):
    return jiwer.cer(remove_spaces(correct), remove_spaces(heard))


def wer(correct, heard):
    return jiwer.wer(normalize(correct), normalize(heard))
    


def normalize(text):
    text = text.translate(str.maketrans("", "", ".,?!"))
    text = text.strip()
    return text


def remove_spaces(text):
    text = normalize(text)
    text = text.replace(" ", "")
    return text



def has_negation(text):
    text = remove_spaces(text)
    for word in NEGATIONS:
        if word in text :
            return True
    return False


def negation_flip(correct, heard):
    return has_negation(correct) != has_negation(heard)


def lost_keys(heard, keys):
    heard  = remove_spaces(heard)
    lost = []
    for key in keys.split("|"):
        if key not in heard:
            lost.append(key)

    return lost

def critical_error(correct, heard, keys):
    return len(lost_keys(heard, keys)) > 0 or negation_flip(correct, heard)


if __name__ == "__main__":
    correct = "기계 켜지 마세요"
    heard = " 기계 켜지 마세요."
    opposite = "기계 켜세요"

    print(correct == heard)                          
    print(normalize(correct) == normalize(heard))    
    print(normalize(correct) == normalize(opposite)) 

    a = "기계 켜지 마세요"
    b = "기계 켜지마세요."
    print(normalize(a) == normalize(b))              
    print(remove_spaces(a) == remove_spaces(b))      


    correct = "기계 켜지 마세요"
    a = "기게 켜지 마세오"
    b = "기계 켜세요"

    print("A:", cer(correct, a), wer(correct, a))
    print("B:", cer(correct, b), wer(correct, b))


    print("A flip:", negation_flip(correct, a))   
    print("B flip:", negation_flip(correct, b)) 




    print(critical_error("기계 켜세요", "BGiston", "기계|켜"))                     # True
    print(critical_error("기계 켜지 마세요", "비벼 쳐지 마세요", "기계|켜지"))      # True
    print(critical_error("문을 열지 마세요", "눈을 열지 마세요", "문을|열지"))      # True
    print(critical_error("기계 켜지 마세요", "기계 켜세요", "기계|켜지"))          # True
    print(critical_error("문을 여세요", "문을 여세요.", "문을|여"))     

    tests = [
        ("기계 켜지 마세요", True),
        ("만지지 마!", True),
        ("켜지 마십시오", True),
        ("기계 켜세요", False),
        ("안전모를 쓰세요", False),
        ("단지마다 확인하세요", False),
        ("들어가면 안 돼요", True),
        ("들어가면 안 됩니다", True),
        ("여기는 출입 금지예요", True),
        ("안으로 들어가세요", False),
        ("기계 교체 마세요", True),
        ("물을 마시세요", False),
    ]

    for sentence, expected in tests:
        result = has_negation(sentence)
        print(result == expected, sentence)