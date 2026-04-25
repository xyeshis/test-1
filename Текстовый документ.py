class Test:
    def __str___(self):
        return 'Объект Test'
        
    def __repr__(self):
        return 'Test()'
        
tests = [Test(), Test()]
print(tests)