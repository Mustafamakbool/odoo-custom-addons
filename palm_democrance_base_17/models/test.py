A = """
iqamaID:int
insuredName:str
insuredEmail:str
insuredPhone:str

vehicleMake:str
vehicleModel:str
vehicleYear:int
vehicleSequenceNo:str
vehiclePlateNo:str

quoteNo:int
dateOfQuote:date
timeOfQuote:time
quoteStatus:str
expiryOfQuote:date
salesChannel:str
source:str
partner:str
productCategory:str
productSubproduct:str
badGuyProtection:bool
peaceOfMindCover:bool
collisionCover:bool
personalAccident:bool
replacementCar:bool
internationalTraveller:bool
roadsideAssistance:bool
alwaysOnTheRoadCover:bool
referralNote:str
promoCode:str

premiumInfo:double

mileage:int
promoAlerts:bool
previoiusInsurer:str
NCD:int

"""

B = """ 
iqamaID:int
insuredName:str
insuredEmail:str
insuredPhone:str

vehicleMake:str
vehicleModel:str
vehicleYear:int
vehicleSequenceNo:str
vehiclePlateNo:str

quoteNo:int
dateOfQuote:date
timeOfQuote:time
quoteStatus:str
expiryOfQuote:date
salesChannel:str
source:str
partner:str
productCategory:str
productSubproduct:str
badGuyProtection:bool
peaceOfMindCover:bool
collisionCover:bool
personalAccident:bool
replacementCar:bool
internationalTraveller:bool
roadsideAssistance:bool
alwaysOnTheRoadCover:bool
referralNote:str
promoCode:str

premiumInfo:double

mileage:int
promoAlerts:bool
previoiusInsurer:str
NCD:int

"""

C = """
iqamaID:int
insuredName:str
insuredEmail:str
insuredPhone:str

vehicleMake:str
vehicleModel:str
vehicleYear:int
vehicleSequenceNo:str
vehiclePlateNo:str

quoteNo:int
dateOfQuote:date
timeOfQuote:time
quoteStatus:str
expiryOfQuote:date
salesChannel:str
source:str
partner:str
productCategory:str
productSubproduct:str
badGuyProtection:bool
peaceOfMindCover:bool
collisionCover:bool
personalAccident:bool
replacementCar:bool
internationalTraveller:bool
roadsideAssistance:bool
alwaysOnTheRoadCover:bool
referralNote:str
promoCode:str

premiumInfo:double

mileage:int
promoAlerts:bool
previoiusInsurer:str
NCD:int

"""

D = """
iqamaID:int
insuredName:str
insuredEmail:str
insuredPhone:str

vehicleMake:str
vehicleModel:str
vehicleYear:int
vehicleSequenceNo:str
vehiclePlateNo:str

policyNo:int
policyIssuanceDate:date
policyIssuanceTime:time
policyStartDate:date
policyEndDate:date
policyStatus:str
salesChannel:str
source:str
partner:str
productCategory:str
productSubproduct:str
badGuyProtection:bool
peaceOfMindCover:bool
collisionCover:bool
personalAccident:bool
replacementCar:bool
internationalTraveller:bool
roadsideAssistance:bool
alwaysOnTheRoadCover:bool
referralNote:str
promoCode:str
najemLinking:bool
najemLinkingDate:date
najemLinkingTime:time
policyCovers:
policyLimits:
policyAnnual:
policyDeductibles:

paymentMethod:str
transactionType:str
trxNo:int
trxDate:date
paymentStatus:str
paymentReferenceNo:str
premiumInfo:double

mileage:int
promoAlerts:bool
previoiusInsurer:str
NCD:int

"""


A = sorted([x for x in A.split("\n") if x.strip()])
B = sorted([x for x in B.split("\n") if x.strip()])
C = sorted([x for x in C.split("\n") if x.strip()])
D = sorted([x for x in D.split("\n") if x.strip()])

def find_unique_elements(lists):
    all_elements = set().union(*lists)
    unique_elements = []

    for element in all_elements:
        count = sum(1 for lst in lists if element in lst)
        if element not in A or element not in B or element not in C or element not in D:
            print(element)
            if element in A:
                print("-A")
            if element in B:
                print("-B")
            if element in C:
                print("-C")
            if element in D:
                print("-D")

        # if count == 1:
        #     unique_elements.append(element)
        # elif count == 2:
        #     unique_elements.append(element)

    return unique_elements

result = find_unique_elements([A, B, C, D])
# for element in result:
#     print(element)
