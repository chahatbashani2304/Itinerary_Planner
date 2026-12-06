F1=open("test.txt","w")
F1.write("i am doom\n")
F1.write("i am ironman\n")
F1.close
F1=open("test.txt","r")
line=F1.readlines()
print(line[1])
