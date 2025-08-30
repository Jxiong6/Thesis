def compute_squares(data):
   def square(x):
    return x * x

   results = [square(x) for x in data]
   print("Squares:", results)
   return results