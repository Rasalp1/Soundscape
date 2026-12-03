"""Authored native Serum modulation and FX, expressed in observed plain units."""

def configure(processor, controller, role):
    names = ('Aurora', 'Prism', 'Root')
    controller['presetName'] = f'Soundscape - {names[role]}'
    controller['presetAuthor'] = 'Soundscape'
    # Smooth, asymmetric cycle: this is our shape, not copied preset content.
    for i, rate in enumerate(((0.047, 0.071, 0.019, 0.113), (0.31, 0.17, 0.037, 0.097), (0.067, 0.043, 0.023, 0.031))[role]):
        processor[f'LFO{i}'] = {
            'curveData': {'numPoints': 5, 'xVals': [0., .20, .52, .81, 1., 1.],
                          'yVals': ([.5, 1., .45, 0., .5, 0.] if i % 2 == 0
                                    else [.5, .12, .62, 1., .5, 0.]),
                          'curveVals': [.35, .65, .35, .65, .5, .5]},
            'pathData': {},
            'plainParams': {'kParamRate': rate, 'kParamBeatSync': 0.,
                            'kParamMode': 'Free', 'kParamMono': 1., 'kParamSmooth': 18.}}
    # Warm lowpass parallel filters (L12) to ensure deep high-cut warmth across all voices
    processor['VoiceFilter0']['plainParams'].update(kParamType='L12', kParamEnable=1.)
    processor['VoiceFilter1']['plainParams'].update(kParamType='L12', kParamEnable=1.)
    for i, name in enumerate(('Motion', 'Colour', 'Space', 'Air')):
        processor[f'Macro{i}'].update(name=name, plainParams={'kParamValue': (65.,35.,85.,60.)[i]})
        controller[f'Macro{i}'] = {'name': name}
    def fx(kind, type_id, **params):
        return {'type': type_id, kind: {'plainParams': params}}
    if role == 2:
        processor['FXRack0']['FX'] = []
    else:
        processor['FXRack0']['FX'] = [
            fx('FXChorus',3,kParamRate=.17,kParamDelay=7.,kParamDelay2=11.,
               kParamDepth=3.8,kParamFeedback=10.,kParamFilt=4500.,kParamWet=(28.,12.)[role]),
            fx('FXDelay',4,kParamBeatSync=0.,kParamTimeL=.61,kParamTimeR=.89,
               kParamFeedback=42.,kParamFreq=2200.,kParamBW=2.4,kParamWet=(28.,22.)[role]),
            fx('FXReverb',6,kParamType='kHall',kParamDelay=35.,kParamSize=96. if role == 0 else 78.,
               kParamFeedback=82. if role == 0 else 46.,kParamFreq=30.,kParamFreqB=25.,kParamWidth=100.,
               kParamWet=(55.,30.)[role])]
    routes=[]
    def route(source, module, module_id, parameter, param_id, amount, bipolar=False, via=0):
        routes.append({'source':[source,via], 'destModuleTypeString':module,
                       'destModuleID':module_id,'destModuleParamName':parameter,
                       'destModuleParamID':param_id,
                       'plainParams':{'kParamAmount':float(amount),'kParamBipolar':float(bipolar)}})
    # LFO 1/2 = sources 6/7; macro sources 25..28. Macro 1 scales motion.
    depth=(42,34,12)[role]
    route(6,'WTOsc',0,'kParamTablePos',6,depth,True,25)
    route(7,'WTOsc',1,'kParamTablePos',6,-depth*.8,True,25)
    route(6,'VoiceFilter',0,'kParamFreq',3,17 if role!=2 else 7,True,25)
    route(7,'VoiceFilter',1,'kParamFreq',3,-10,True,25)
    route(7,'Oscillator',1,'kParamPan',2,16,True,25)
    route(26,'VoiceFilter',0,'kParamFreq',3,18)
    route(26,'VoiceFilter',0,'kParamDrive',5,12)
    if role != 2:
        route(27,'FXDelay',1,'kParamWet',1,12)
        route(27,'FXReverb',2,'kParamWet',1,16)
        route(28,'Oscillator',1,'kParamVolume',1,12)
        route(7,'FXChorus',0,'kParamWet',1,5,True,25)
    route(28,'VoiceFilter',1,'kParamFreq',3,15)
    if role == 0:
        # Slow independent air scan and breathing: small gains preserve headroom.
        route(8,'WTOsc',2,'kParamTablePos',6,32,True,25)
        route(8,'Oscillator',2,'kParamVolume',1,8,True,25)
        route(9,'Oscillator',2,'kParamPan',2,-12,True,25)
        route(8,'Oscillator',1,'kParamVolume',1,-8,True,25)
        route(28,'Oscillator',2,'kParamVolume',1,7)
        route(9,'WTOsc',0,'kParamTablePos',6,5,True,25)
    for i in range(64):
        processor[f'ModSlot{i}'] = routes[i] if i < len(routes) else {'plainParams': {}}
    return processor, controller
