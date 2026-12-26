import jiwer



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